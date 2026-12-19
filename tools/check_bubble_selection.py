#!/usr/bin/env python3
"""Compare a bubble-selection contract with trusted pinned Lua source."""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    panel_path = args.repo / 'Lua/Game/UI/AvgBubble/AvgBubblePanel.lua'
    story_path = args.repo / 'Lua/Game/UI/Avg/_en/Config/BBm00_01.lua'
    src = panel_path.read_text(encoding='utf8')
    start = src.index('function AvgBubblePanel:ParseAvgBubbleConfig()')
    end = src.index('\nreturn AvgBubblePanel', start)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('AvgBubblePanel={}; GetAvgLuaRequireRoot=function() return "" end; printError=function() end\n' + src[start:end])
    parse = lua.eval('function(s) local f,e=load(s,"fixture","t",{}); if not f then error(e) end return f() end')
    lua.execute('function require(path) return fixture end')
    fixture = parse(story_path.read_text(encoding='utf8'))
    synthetic = parse('return {{cmd="SetGroupId",param={1}},{cmd="SetBubbleUIType",param={2}},'
                      '{cmd="SetBubble",param={"first"}},{cmd="End"},'
                      '{cmd="SetGroupId",param={"1"}},{cmd="SetBubbleUIType",param={3}},'
                      '{cmd="SetBubble",param={"second"}},{cmd="SetGroupId",param={"2"}},'
                      '{cmd="SetBubble",param={"third"}}}')

    def case(name, rows, group):
        match, bubble_type, expected = False, 1, []
        for i in range(1, len(rows)+1):
            row = rows[i]
            row['__test_ordinal'] = i
            cmd, params = row['cmd'], row['param']
            if cmd == 'SetGroupId':
                match = group == 'PLAY_ALL_PLAY_ALL' or str(params[1]) == group
            if match and cmd == 'SetBubbleUIType':
                bubble_type = params[1]
            elif match and cmd == 'SetBubble':
                expected.append(i)
        lua.globals().fixture = rows
        state = lua.table_from({'sAvgId': 'fixture', 'sGroupId': group, 'nCurLanguageIdx': 1,
                                'nBubbleType': 1, 'tbAvgBBCmdCfg': lua.table()})
        ok = lua.globals().AvgBubblePanel.ParseAvgBubbleConfig(state)
        actual = [state.tbAvgBBCmdCfg[i]['__test_ordinal'] for i in range(1, len(state.tbAvgBBCmdCfg)+1)]
        assert actual == expected and state.nBubbleType == bubble_type and ok == bool(expected), name
        return {'name': name, 'group': group, 'source_ordinals': actual, 'final_bubble_type': bubble_type, 'success': ok}

    cases = [case('real_group_1', fixture, '1'), case('real_play_all', fixture, 'PLAY_ALL_PLAY_ALL'),
             case('real_missing', fixture, 'missing'), case('synthetic_repeat_and_numeric', synthetic, '1'),
             case('synthetic_play_all', synthetic, 'PLAY_ALL_PLAY_ALL')]
    report = {'schema': 'bubble-selection-spec-check-v1', 'lua_version': lua.eval('_VERSION'),
              'source_sha256': {str(p.relative_to(args.repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [panel_path, story_path]}, 'cases': cases}
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
    print(f'{len(cases)} bubble selection cases passed')


if __name__ == '__main__':
    main()
