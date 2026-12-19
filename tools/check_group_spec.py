#!/usr/bin/env python3
"""Compare the group-selection specification with the pinned Lua implementation.

Runs trusted local source as Lua using lupa, never untrusted story files. A Lua
environment without globals is not a resource sandbox (e.g. infinite loops).
This probes source behavior, not the installed game's potentially different build.
"""
import argparse
import hashlib
import json
from pathlib import Path

from lupa import LuaRuntime


def specified(rows, head, group):
    match = False
    output = []
    for row in rows:
        if row['cmd'] == 'SetGroupId':
            match = (head == 'DP' and group == 'PLAY_ALL_PLAY_ALL') or row.get('param1') == group
            if match and head == 'PM':
                output.append({'cmd': 'SetPhone', 'source_ordinal': None, 'param': [0, 1, 1]})
        elif match or row['cmd'] == 'End':
            output.append({'cmd': row['cmd'], 'source_ordinal': row['source_ordinal']})
    return output


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--source', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path)
    args = ap.parse_args()
    lua_path = args.source / 'Lua/Game/UI/Avg/AvgPanel.lua'
    story_path = args.source / 'Lua/Game/UI/Avg/_en/Config/DP_multi01.lua'
    panel = lua_path.read_text(encoding='utf-8')
    marker = 'function AvgPanel:ParseGroup(data, sHead, sGroupId)'
    function = panel[panel.index(marker):panel.index('\nfunction AvgPanel:FindCmdProcFunc', panel.index(marker))]
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('AvgPanel = {}\n' + function)
    read_story = lua.eval('function(s) local f,e=load(s,"fixture","t",{}); if not f then error(e) end; return f() end')
    fixture = read_story(story_path.read_text(encoding='utf-8'))

    def rows_from_lua(table):
        result = []
        for i in range(1, len(table) + 1):
            row = table[i]
            row['__spec_test_ordinal'] = i
            result.append({'cmd': row['cmd'], 'param1': row['param'][1] if row['param'] else None,
                           'source_ordinal': i})
        return result

    def run_case(name, table, head, group):
        rows = rows_from_lua(table)
        actual_lua = lua.globals().AvgPanel.ParseGroup(lua.globals().AvgPanel, table, head, group)
        actual = []
        for i in range(1, len(actual_lua) + 1):
            row = actual_lua[i]
            entry = {'cmd': row['cmd'], 'source_ordinal': row['__spec_test_ordinal']}
            if entry['source_ordinal'] is None:
                entry['param'] = [row['param'][j] for j in range(1, 4)]
            actual.append(entry)
        expected = specified(rows, head, group)
        if actual != expected:
            raise AssertionError(f'{name}: actual={actual!r}; specified={expected!r}')
        return {'case': name, 'head': head, 'group': group, 'output_count': len(actual), 'output': actual}

    cases = [run_case('commission_group_1', fixture, 'DP', '1'),
             run_case('commission_group_2', fixture, 'DP', '2'),
             run_case('commission_all', fixture, 'DP', 'PLAY_ALL_PLAY_ALL'),
             run_case('commission_missing', fixture, 'DP', 'not-a-group')]
    synthetic = read_story('return {{cmd="End"},{cmd="SetGroupId",param={"a"}},{cmd="A"},'
                           '{cmd="SetGroupId",param={"b"}},{cmd="B"},{cmd="End"},'
                           '{cmd="SetGroupId",param={"a"}},{cmd="C"},{cmd="End"}}')
    cases += [run_case('repeated_groups', synthetic, 'DP', 'a'),
              run_case('phone_insertion', synthetic, 'PM', 'a'),
              run_case('all_sentinel_is_dp_only', synthetic, 'PM', 'PLAY_ALL_PLAY_ALL')]
    report = {'schema': 'avg-group-spec-check-v1',
              'sources': {'avg_panel_sha256': hashlib.sha256(lua_path.read_bytes()).hexdigest(),
                          'commission_story_sha256': hashlib.sha256(story_path.read_bytes()).hexdigest()},
              'cases': cases}
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding='utf-8')
    print(f'{len(cases)} cases passed; commission group 1: {len(cases[0]["output"])} output rows')


if __name__ == '__main__':
    main()
