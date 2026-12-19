#!/usr/bin/env python3
"""Non-executing, byte-preserving edits to a conservative subset of story Lua.

Requires tree-sitter==0.27.0 and tree-sitter-lua==0.5.0. Locations are
syntactic table-field ordinals, not evaluated Lua table indexes.
"""
import argparse
import json
import math
from pathlib import Path
from tree_sitter import Language, Parser
import tree_sitter_lua


class DocumentError(ValueError):
    pass


def children(node, typ):
    return [c for c in node.named_children if c.type == typ]


def fields(table):
    return children(table, 'field')


def value_of(field):
    named = [n for n in field.named_children if n.type != 'comment']
    return named[-1] if named else None


def is_implicit(field):
    return not any(c.type == '=' for c in field.children)


def encode_literal(value):
    if value is None:
        return b'nil'
    if isinstance(value, bool):
        return b'true' if value else b'false'
    if isinstance(value, str):
        out = bytearray(b'"')
        for ch in value:
            n = ord(ch)
            if ch == '"': out.extend(b'\\"')
            elif ch == '\\': out.extend(b'\\\\')
            elif n < 32 or n == 127: out.extend(('\\%03d' % n).encode('ascii'))
            else: out.extend(ch.encode('utf8'))
        return bytes(out + b'"')
    if isinstance(value, int):
        return str(value).encode('ascii')
    if isinstance(value, float) and math.isfinite(value):
        return repr(value).encode('ascii')
    raise DocumentError('replacement must be a finite JSON scalar (string, number, boolean, or null)')


class StoryDocument:
    def __init__(self, source):
        self.source = source
        self.parser = Parser(Language(tree_sitter_lua.language()))
        try:
            source.decode('utf8')
        except UnicodeDecodeError as e:
            raise DocumentError('only valid UTF-8 source is supported') from e
        root = self.parser.parse(source).root_node
        if root.has_error:
            raise DocumentError('Lua syntax error or syntax unsupported by this parser')
        statements = [n for n in root.named_children if n.type != 'comment']
        if len(statements) != 1 or statements[0].type != 'return_statement':
            raise DocumentError('expected a single return statement; executable module body is unsupported')
        lists = children(statements[0], 'expression_list')
        values = lists[0].named_children if len(lists) == 1 else []
        if len(values) != 1 or values[0].type != 'table_constructor':
            raise DocumentError('expected return of a single literal table')
        self.table = values[0]
        self.rows = fields(self.table)
        if any(not is_implicit(f) or value_of(f).type != 'table_constructor' for f in self.rows):
            raise DocumentError('story root must contain only implicit table-constructor rows')

    def row(self, ordinal):
        if ordinal < 1 or ordinal > len(self.rows):
            raise DocumentError(f'row ordinal out of range: {ordinal}')
        return value_of(self.rows[ordinal - 1])

    def field(self, row, name):
        matches = []
        for f in fields(self.row(row)):
            # Bracket keys and computed keys could alias a field; do not guess.
            if any(c.type == '[' for c in f.children):
                raise DocumentError('computed or bracket row keys are unsupported for edits')
            names = [c for c in f.children if c.type == 'identifier']
            if not is_implicit(f) and names and self.source[names[0].start_byte:names[0].end_byte] == name.encode('ascii'):
                matches.append(f)
        if len(matches) != 1:
            raise DocumentError(f'expected exactly one {name!r} field, found {len(matches)}')
        return value_of(matches[0])

    def argument(self, row, ordinal):
        param = self.field(row, 'param')
        if param.type != 'table_constructor':
            raise DocumentError('param is not a literal table')
        fs = fields(param)
        if any(not is_implicit(f) for f in fs):
            raise DocumentError('keyed parameter tables are unsupported for ordinal edits')
        if ordinal < 1 or ordinal > len(fs):
            raise DocumentError(f'argument ordinal out of range: {ordinal}')
        return value_of(fs[ordinal - 1])

    def replace(self, node, value):
        # Never replace an expression whose evaluation could have side effects.
        signed_number = (node.type == 'unary_expression' and len(node.children) == 2
                         and node.children[0].type == '-' and node.children[1].type == 'number')
        if node.type not in {'string', 'number', 'true', 'false', 'nil'} and not signed_number:
            raise DocumentError(f'replacing syntax type {node.type!r} is unsupported')
        replacement = encode_literal(value)
        result = self.source[:node.start_byte] + replacement + self.source[node.end_byte:]
        StoryDocument(result)  # reject malformed output
        return result


    def row_source(self, ordinal):
        node = self.rows[ordinal - 1] if 1 <= ordinal <= len(self.rows) else None
        if node is None:
            raise DocumentError(f'row ordinal out of range: {ordinal}')
        return self.source[node.start_byte:node.end_byte]

    def insert_row(self, before, row_source):
        """Insert one literal row before a 1-based ordinal; len(rows)+1 appends.

        Existing bytes are unchanged except for a comma if the old final row
        had no separator. Row source must be exactly one table constructor.
        """
        if before < 1 or before > len(self.rows) + 1:
            raise DocumentError(f'insertion ordinal out of range: {before}')
        if not isinstance(row_source, bytes):
            raise DocumentError('row source must be bytes')
        wrapped = StoryDocument(b'return {' + row_source + b'}')
        if len(wrapped.rows) != 1 or wrapped.rows[0].start_byte != 8 or wrapped.rows[0].end_byte != 8 + len(row_source):
            raise DocumentError('row source must be exactly one bare table constructor')
        newline = b'\r\n' if b'\r\n' in self.source else b'\n'
        patches = []
        if before <= len(self.rows):
            target = self.rows[before-1]
            line = self.source.rfind(b'\n', 0, target.start_byte) + 1
            indent = self.source[line:target.start_byte]
            if indent.strip(b' \t\r'):
                indent = b' '
            patches.append((target.start_byte, target.start_byte, row_source+b','+newline+indent))
        else:
            closing = next(c for c in reversed(self.table.children) if c.type == '}')
            if self.rows:
                last = self.rows[-1]
                between = [c for c in self.table.children if last.end_byte <= c.start_byte < closing.start_byte]
                if not any(c.type in (',', ';') for c in between):
                    patches.append((last.end_byte,last.end_byte,b','))
            patches.append((closing.start_byte,closing.start_byte,newline+row_source+b','+newline))
        return self._apply_structural(patches)

    def delete_row(self, ordinal):
        """Delete the row and one delimiter; preserve all external trivia."""
        self.row(ordinal)
        node = self.rows[ordinal-1]
        siblings = self.table.children
        index = next(i for i,c in enumerate(siblings) if c.id == node.id)
        separator = None
        for item in siblings[index+1:]:
            if item.type in (',',';'):
                separator = item
                break
            if item.type in ('field','}'):
                break
        if separator is None:
            for item in reversed(siblings[:index]):
                if item.type in (',',';'):
                    separator = item
                    break
                if item.type in ('field','{'):
                    break
        patches = [(node.start_byte,node.end_byte,b'')]
        if separator is not None:
            patches.append((separator.start_byte,separator.end_byte,b''))
        return self._apply_structural(patches)

    def move_row(self, ordinal, before):
        """Move row before an ordinal in the original sequence; N+1 means end."""
        if before < 1 or before > len(self.rows) + 1:
            raise DocumentError(f'insertion ordinal out of range: {before}')
        row = self.row_source(ordinal)
        if before in (ordinal, ordinal+1):
            return self.source
        removed = StoryDocument(self.delete_row(ordinal))
        destination = before - 1 if before > ordinal else before
        return removed.insert_row(destination, row)

    def _apply_structural(self, patches):
        output = self.source
        for _, (start, end, replacement) in sorted(enumerate(patches), key=lambda item: (item[1][0], item[1][1], item[0]), reverse=True):
            output = output[:start] + replacement + output[end:]
        StoryDocument(output)
        return output


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('input', type=Path)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--row', type=int, help='one-based syntactic row ordinal')
    sel = ap.add_mutually_exclusive_group(required=True)
    sel.add_argument('--arg', type=int, help='one-based syntactic param ordinal')
    sel.add_argument('--field', help='named row field')
    sel.add_argument('--copy', action='store_true', help='export the unmodified source bytes')
    sel.add_argument('--delete-row', type=int, help='delete a one-based syntactic row')
    sel.add_argument('--insert-before', type=int, help='insert before a one-based syntactic row; N+1 appends')
    sel.add_argument('--move-before', type=int, help='move --row before this original ordinal; N+1 appends')
    ap.add_argument('--row-source', type=Path, help='UTF-8 file containing exactly one bare row table')
    ap.add_argument('--value-json', help='new JSON scalar; null produces Lua nil')
    args = ap.parse_args()
    if args.input.resolve() == args.output.resolve():
        ap.error('output must differ from input; originals are never overwritten')
    if args.copy or args.delete_row is not None:
        if args.row is not None or args.value_json is not None or args.row_source is not None:
            ap.error('--copy and --delete-row cannot be combined with --row, --value-json or --row-source')
    elif args.insert_before is not None:
        if args.row_source is None or args.row is not None or args.value_json is not None:
            ap.error('--insert-before requires --row-source only')
    elif args.move_before is not None:
        if args.row is None or args.row_source is not None or args.value_json is not None:
            ap.error('--move-before requires --row only')
    elif args.row is None or args.value_json is None or args.row_source is not None:
        ap.error('field and argument editing requires --row and --value-json')
    try:
        doc = StoryDocument(args.input.read_bytes())
        if args.copy:
            args.output.write_bytes(doc.source)
            print(f'copied {len(doc.source)} source bytes to {args.output}')
            return
        if args.delete_row is not None or args.insert_before is not None or args.move_before is not None:
            if args.delete_row is not None:
                result = doc.delete_row(args.delete_row)
            elif args.insert_before is not None:
                result = doc.insert_row(args.insert_before, args.row_source.read_bytes())
            else:
                result = doc.move_row(args.row, args.move_before)
            args.output.write_bytes(result)
            print(f'edited structure; output {args.output}')
            return
        value = json.loads(args.value_json, parse_constant=lambda s: (_ for _ in ()).throw(DocumentError('non-finite number')))
        if args.field and not args.field.isascii():
            raise DocumentError('field must be ASCII')
        node = doc.argument(args.row, args.arg) if args.arg is not None else doc.field(args.row, args.field)
        result = doc.replace(node, value)
        args.output.write_bytes(result)
        print(f'edited row {args.row}, bytes {node.start_byte}:{node.end_byte}; output {args.output}')
    except (DocumentError, ValueError, UnicodeError) as e:
        ap.error(str(e))


if __name__ == '__main__':
    main()
