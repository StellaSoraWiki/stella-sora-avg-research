#!/usr/bin/env python3
"""Probe the pinned editor's real serializer on trusted local fixtures.

Requires lupa. This runs Lua from the source checkout: only use trusted inputs.
No game files are written. Lupa's Lua version need not match the game runtime.
"""
import argparse
import hashlib
import json
from pathlib import Path

from lupa import LuaRuntime, lua_type


def section(text, start, end):
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=Path('/tmp/ss-lua-research'))
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    root = args.source / 'Lua/Game/UI/Avg'
    editor_path = root / 'Editor/AvgEditorCtrl.lua'
    cmd_path = root / 'Editor/CmdInfo.lua'
    utils_path = args.source / 'Lua/utils.lua'
    editor = editor_path.read_text(encoding='utf-8')
    utils = utils_path.read_text(encoding='utf-8')
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('PlayerData={Base={}}; AvgEditorCtrl={}')
    lua.execute(section(utils, 'function Avg_ProcEnquotes(s)', '\nfunction Avg_ProcContactsIcon_M_F'))
    lua.globals().CmdInfo = lua.execute(cmd_path.read_text(encoding='utf-8'))
    lua.execute(section(editor, 'function AvgEditorCtrl:SAVE_AVG_CONFIG(', '\nfunction AvgEditorCtrl:DO_SAVE_LUA_FILE('))
    lua.execute('function AvgEditorCtrl:DO_SAVE_LUA_FILE(path, lines) self.saved=table.concat(lines,"\\n") end')
    parse = lua.eval('function(s) local f,e=load(s,"fixture","t",{}); if not f then return nil,e end; return f() end')
    describe = lua.eval('function(rows) local n=0; local c={} for i,r in ipairs(rows) do n=n+1; c[r.cmd]=(c[r.cmd] or 0)+1 end return n,c end')

    def differences(left, right, path='$'):
        if lua_type(left) == 'table' and lua_type(right) == 'table':
            keys = set(left.keys()) | set(right.keys())
            result = []
            for key in sorted(keys, key=lambda x: (str(type(x)), str(x))):
                result.extend(differences(left[key], right[key], f'{path}[{key!r}]'))
            return result
        if type(left) != type(right) or left != right:
            def display(value):
                return '<Lua table>' if lua_type(value) == 'table' else value
            return [{'path': path, 'input': display(left), 'output': display(right)}]
        return []

    def probe(name, text):
        rows = parse(text)
        if isinstance(rows, tuple):
            raise ValueError(f'{name}: invalid input: {rows[1]}')
        count, cmds = describe(rows)
        unsupported = sorted((cmd, n) for cmd, n in cmds.items()
                             if lua.globals().CmdInfo['TbDataToCfgStr_' + cmd] is None)
        try:
            lua.globals().AvgEditorCtrl.SAVE_AVG_CONFIG(lua.globals().AvgEditorCtrl, rows, 'not-written')
            saved = lua.globals().AvgEditorCtrl.saved
            result = parse(saved)
            if isinstance(result, tuple):
                result_count, error, diff = None, result[1], None
            else:
                result_count, error = describe(result)[0], None
                diff = differences(rows, result)
            return {'name': name, 'input_count': count, 'unsupported': unsupported,
                    'output_count': result_count, 'load_error': error, 'output_sha256': hashlib.sha256(saved.encode()).hexdigest(),
                    'semantic_difference_count': len(diff) if diff is not None else None,
                    'first_semantic_differences': diff[:10] if diff is not None else None,
                    'output': saved if name.startswith('synthetic_') else None}
        except Exception as exc:
            return {'name': name, 'input_count': count, 'unsupported': unsupported,
                    'serializer_error': str(exc).split('\n')[0]}

    fixtures = [root / '_en/Config/CG_disc4055.lua', root / '_en/Config/DP_multi01.lua']
    cases = [probe(p.name, p.read_text(encoding='utf-8')) for p in fixtures]
    cases += [probe('synthetic_unknown_first', 'return {{cmd="Unknown"},{cmd="End"}}'),
              probe('synthetic_unknown_later', 'return {{cmd="Wait",param={1}},{cmd="Unknown"},{cmd="End"}}'),
              probe('synthetic_string_nil', 'return {{cmd="Comment",param={"nil"}},{cmd="End"}}'),
              probe('synthetic_extra_fields', 'return {{cmd="Wait",param={1,2},extra="keep"},{cmd="End"}}')]
    by_name = {case['name']: case for case in cases}
    assert by_name['CG_disc4055.lua']['semantic_difference_count'] == 0
    assert by_name['DP_multi01.lua']['semantic_difference_count'] == 0
    assert by_name['synthetic_unknown_first']['load_error'] is not None
    assert by_name['synthetic_unknown_later']['output_count'] == 2
    assert by_name['synthetic_string_nil']['first_semantic_differences'][0]['output'] is None
    assert by_name['synthetic_extra_fields']['semantic_difference_count'] == 2
    report = {'schema': 'original-editor-save-probe-v1', 'lua_version': lua.eval('_VERSION'),
              'source_sha256': {str(p.relative_to(args.source)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [editor_path, cmd_path, utils_path, *fixtures]}, 'cases': cases}
    rendered = json.dumps(report, indent=2, ensure_ascii=False) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding='utf-8')
    print(rendered)


if __name__ == '__main__':
    main()
