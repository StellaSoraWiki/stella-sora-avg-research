#!/usr/bin/env python3
"""Non-executingly audit one command's literal Lua rows in story files.

Pass one or more --story paths to inspect arbitrary files, or omit --story to
scan every pinned _*/Config/*.lua file under --repo. Only literal returned
tables supported by StoryDocument are analyzed; unsupported files are reported.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import subprocess

from story_document import DocumentError, StoryDocument, fields, is_implicit, value_of


PINNED_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def named_value(source, table, name):
    matches = []
    for field in fields(table):
        if is_implicit(field):
            continue
        identifiers = [child for child in field.children if child.type == "identifier"]
        if identifiers and source[identifiers[0].start_byte:identifiers[0].end_byte] == name.encode("ascii"):
            matches.append(value_of(field))
    if len(matches) > 1:
        raise DocumentError(f"duplicate {name!r} field")
    return matches[0] if matches else None


def literal_command(source, node):
    if node is None or node.type != "string":
        return None
    raw = source[node.start_byte:node.end_byte]
    if len(raw) < 2 or raw[0:1] not in (b'"', b"'") or raw[-1:] != raw[:1]:
        return None
    # Command names in this format are plain ASCII identifiers; reject escapes
    # instead of trying to interpret arbitrary Lua string syntax.
    body = raw[1:-1]
    if b"\\" in body:
        return None
    try:
        return body.decode("ascii")
    except UnicodeDecodeError:
        return None


def type_name(node):
    if node is None:
        return "missing"
    if node.type in ("true", "false"):
        return "boolean"
    if node.type == "nil":
        return "nil"
    if node.type == "number":
        return "number"
    if node.type == "string":
        return "string"
    if node.type == "table_constructor":
        return "table"
    if node.type == "unary_expression":
        return "expression"
    return "expression"


def literal_token(source, node):
    if node is None:
        return None
    if node.type in ("string", "number", "true", "false", "nil"):
        return source[node.start_byte:node.end_byte].decode("utf-8")
    if (node.type == "unary_expression" and len(node.children) == 2
            and node.children[0].type in ("-", "+") and node.children[1].type == "number"):
        return source[node.start_byte:node.end_byte].decode("utf-8")
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--story", type=Path, action="append", help="one story Lua file; repeatable")
    parser.add_argument("--command", required=True)
    parser.add_argument("--max-slots", type=int, default=64)
    parser.add_argument("--value-position", type=int, action="append", default=[],
                        help="also count raw literal tokens at this syntactic param position; repeatable")
    parser.add_argument("--max-distinct-values", type=int, default=128)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.max_slots < 1:
        parser.error("--max-slots must be positive")
    if args.max_distinct_values < 1:
        parser.error("--max-distinct-values must be positive")
    if any(position < 1 for position in args.value_position):
        parser.error("--value-position values must be positive")

    if args.story:
        paths = sorted(path.resolve() for path in args.story)
        mode = "explicit_story_files"
        repo_commit = None
    else:
        repo = args.repo.resolve()
        commit = subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
        ).strip()
        if commit != PINNED_COMMIT:
            raise SystemExit(f"expected source commit {PINNED_COMMIT}, got {commit}")
        avg = repo / "Lua/Game/UI/Avg"
        paths = sorted(avg.glob("_*/Config/*.lua"))
        mode = "pinned_config_corpus"
        repo_commit = commit

    rows = 0
    missing_param = 0
    non_table_param = 0
    keyed_param_rows = 0
    slot_types = defaultdict(Counter)
    keyed_slots = Counter()
    omitted_fields_over_max_slots = 0
    value_positions = sorted(set(args.value_position))
    literal_counts = {position: Counter() for position in value_positions}
    literal_non_literal = Counter()
    literal_missing = Counter()
    literal_omitted = Counter()
    manifest = hashlib.sha256()
    failures = []
    for path in paths:
        try:
            raw = path.read_bytes()
            document = StoryDocument(raw)
            if args.story:
                manifest_path = str(path)
            else:
                manifest_path = path.relative_to(args.repo.resolve()).as_posix()
            manifest.update(manifest_path.encode("utf-8"))
            manifest.update(b"\0")
            manifest.update(hashlib.sha256(raw).digest())
            manifest.update(b"\n")
            for row in document.rows:
                command_node = named_value(raw, value_of(row), "cmd")
                command = literal_command(raw, command_node)
                if command != args.command:
                    continue
                rows += 1
                params = named_value(raw, value_of(row), "param")
                if params is None:
                    missing_param += 1
                    for position in value_positions:
                        literal_missing[position] += 1
                    continue
                if params.type != "table_constructor":
                    non_table_param += 1
                    for position in value_positions:
                        literal_missing[position] += 1
                    continue
                parameter_fields = fields(params)
                for position in value_positions:
                    if position > len(parameter_fields):
                        literal_missing[position] += 1
                        continue
                    token = literal_token(raw, value_of(parameter_fields[position - 1]))
                    if token is None:
                        literal_non_literal[position] += 1
                    elif token in literal_counts[position]:
                        literal_counts[position][token] += 1
                    elif len(literal_counts[position]) < args.max_distinct_values:
                        literal_counts[position][token] = 1
                    else:
                        literal_omitted[position] += 1
                if any(not is_implicit(field) for field in parameter_fields):
                    keyed_param_rows += 1
                for index, field in enumerate(parameter_fields, 1):
                    if index > args.max_slots:
                        omitted_fields_over_max_slots += 1
                        continue
                    slot_types[str(index)][type_name(value_of(field))] += 1
                    if not is_implicit(field):
                        keyed_slots[str(index)] += 1
        except (OSError, DocumentError, UnicodeError) as error:
            failures.append({"path": str(path), "error": str(error).split("\n", 1)[0]})

    result = {
        "schema": "story-command-row-audit-v1",
        "command": args.command,
        "input_mode": mode,
        "repository_commit": repo_commit,
        "file_count": len(paths),
        "parsed_file_count": len(paths) - len(failures),
        "file_manifest_sha256": manifest.hexdigest(),
        "failures": failures,
        "rows": rows,
        "missing_param_table_rows": missing_param,
        "non_table_param_rows": non_table_param,
        "keyed_param_rows": keyed_param_rows,
        "parameter_field_types_by_position": {
            key: dict(sorted(counter.items())) for key, counter in sorted(slot_types.items(), key=lambda pair: int(pair[0]))
        },
        "keyed_field_ordinal_counts": dict(sorted(keyed_slots.items(), key=lambda pair: int(pair[0]))),
        "omitted_fields_over_max_slots": omitted_fields_over_max_slots,
        "max_slots": args.max_slots,
        "limits": [
            "This is a non-executing syntax scan, not proof of runtime behavior.",
            "Only UTF-8 files that StoryDocument can parse as a single returned literal table are analyzed.",
            "Command-name strings with escapes or computed expressions are left unmatched.",
            "Parameter positions are syntactic field ordinals; keyed fields are reported separately and are not evaluated.",
        ],
    }
    if value_positions:
        result["literal_value_frequencies"] = {
            str(position): {
                "raw_literal_counts": dict(sorted(literal_counts[position].items())),
                "retained_distinct_value_count": len(literal_counts[position]),
                "omitted_value_occurrence_count": literal_omitted[position],
                "non_literal_count": literal_non_literal[position],
                "missing_position_count": literal_missing[position],
            }
            for position in value_positions
        }
        result["max_distinct_values"] = args.max_distinct_values
        result["limits"].append(
            "Selected values are raw Lua literal tokens, not decoded strings or evaluated expressions; values beyond the distinct-value cap are counted as omitted occurrences."
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"files={len(paths)} parsed={len(paths) - len(failures)} failures={len(failures)} command_rows={rows}")


if __name__ == "__main__":
    main()
