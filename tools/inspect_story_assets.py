#!/usr/bin/env python3
"""Enumerate asset commands in a trusted Lua story using source path resolution.

This executes trusted Lua under Lupa. It is not a sandbox for untrusted files,
not an execution trace, and does not simulate control flow or runtime variants.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--story', type=Path, required=True)
    ap.add_argument('--anchor', required=True)
    ap.add_argument('--lead-talk', type=int, default=2)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    preset_path = args.repo / 'Lua/Game/UI/Avg/AvgPreset.lua'
    panel_path = args.repo / 'Lua/Game/UI/Avg/AvgPanel.lua'
    lua = LuaRuntime(unpack_returned_tuples=True)
    load = lua.eval('function(s) local f,e=load(s,"trusted_story","t",{}); if not f then error(e) end; return f() end')
    rows = load(args.story.read_text(encoding='utf8'))
    preset = lua.execute(preset_path.read_text(encoding='utf8'))
    src = panel_path.read_text(encoding='utf8')
    start = src.index('function AvgPanel:GetBgCgFgResFullPath(')
    end = src.index('\nfunction AvgPanel:GetAvgContactsData(',start)
    lua.execute('AvgPanel={}; table.indexof=function(t,v) for i,x in ipairs(t) do if x==v then return i end end return -1 end\n'+src[start:end])
    resolver = lua.globals().AvgPanel.GetBgCgFgResFullPath
    controller = lua.table_from({'tbAvgPreset':preset})
    talks = []
    anchor = None
    for i in range(1, len(rows)+1):
        row = rows[i]
        if row['cmd'] == 'SetTalk':
            p = row['param']
            if p and any(isinstance(v,str) and args.anchor in v for _,v in p.items()):
                if anchor is not None:
                    raise ValueError('anchor appears in multiple talk rows')
                anchor = i
            talks.append(i)
    if anchor is None:
        raise ValueError('anchor not found in SetTalk rows')
    prior = [x for x in talks if x < anchor]
    if len(prior) < args.lead_talk or args.lead_talk < 1:
        raise ValueError('invalid lead-talk count')
    begin = prior[-args.lead_talk]
    background_rows = []
    asset_commands = []
    counts = Counter()
    for i in range(begin,len(rows)+1):
        row = rows[i]
        cmd = row['cmd']
        counts[cmd] += 1
        if cmd in ('SetBg','SetFx','SetAudio','SetBGM'):
            p = row['param']
            keys = [k for k in p.keys() if isinstance(k,int) and k > 0] if p else []
            params = [p[j] for j in range(1,max(keys,default=0)+1)]
            entry = {'row_1based':i,'cmd':cmd,'param':params}
            if cmd == 'SetBg':
                entry['source_path_before_gender_personality_remap'] = resolver(controller,p[2])
                background_rows.append(entry)
            asset_commands.append(entry)
    result = {'schema':'story-asset-inventory-v1', 'story':str(args.story), 'story_sha256':digest(args.story),
              'preset_sha256':digest(preset_path),'panel_sha256':digest(panel_path),
              'lua_version':lua.eval('_VERSION'), 'anchor':args.anchor, 'anchor_row_1based':anchor,
              'start_row_1based':begin,'total_story_rows':len(rows),'selected_row_count':len(rows)-begin+1,
              'command_counts':dict(sorted(counts.items())),'background_rows':background_rows,'asset_commands':asset_commands,
              'limitations':'Linear source inventory, not a runtime trace. Prior state, control flow and gender/personality path remapping are not evaluated. Lua tables omit trailing nil syntax.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f'start={begin} anchor={anchor} selected={len(rows)-begin+1} background_commands={len(background_rows)}')


if __name__ == '__main__':
    main()
