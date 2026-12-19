#!/usr/bin/env python3
"""Index four AVG choice families. Input is *trusted* executable Lua, not a sandbox.

Ordinals refer to the optionally group-filtered execution view. This performs
static indexing only, not story playback or semantic validation.
"""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime

PANEL = Path('/tmp/ss-lua-research/Lua/Game/UI/Avg/AvgPanel.lua')
FAMILIES = {
    'ordinary': ('SetChoiceBegin', 'SetChoiceJumpTo', 'SetChoiceEnd', True),
    'phone': ('SetPhoneMsgChoiceBegin', 'SetPhoneMsgChoiceJumpTo', 'SetPhoneMsgChoiceEnd', True),
    'major': ('SetMajorChoice', 'SetMajorChoiceJumpTo', 'SetMajorChoiceEnd', False),
    'personality': ('SetPersonalityChoice', 'SetPersonalityChoiceJumpTo', 'SetPersonalityChoiceEnd', False),
}


def key(value):
    # JSON object keys erase Lua's string/number/boolean distinctions.
    if isinstance(value, bool):
        return ('boolean', value)
    if isinstance(value, str):
        return ('string', value)
    if isinstance(value, (int, float)):
        return ('number', value)
    raise ValueError('unsupported or nil Lua choice key: ' + repr(value))


def encode_key(value):
    return {'type': value[0], 'value': value[1]}


def sortkey(value):
    return json.dumps(encode_key(value), sort_keys=True, ensure_ascii=False)


def init_lua(panel_path=PANEL):
    panel = panel_path.read_text(encoding='utf8')
    start = panel.index('function AvgPanel:RequireAndPreProcAvgConfig(')
    end = panel.index('\nfunction AvgPanel:FindCmdProcFunc', start)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''AvgPanel={}; AvgData={MarkStoryId=function() end}
function table.indexof(t,x) for i,v in ipairs(t) do if v==x then return i end end return 0 end
function require(_) return storyFixture end
'''+panel[start:end])
    return lua


def load_story(lua, path):
    loader = lua.eval('function(s) local f,e=load(s,"story","t",{}); if not f then error(e) end; return f() end')
    return loader(path.read_text(encoding='utf8'))


def select_view(lua, story, head=None, group=None):
    if group is not None and group != '':
        return lua.globals().AvgPanel.ParseGroup(lua.globals().AvgPanel, story, head or '', group)
    return story


def index_view(view):
    maps = {name:{} for name in FAMILIES}
    commands = {cmd:(family,kind,begin) for family,(beg,jump,end,begin) in FAMILIES.items()
                for cmd,kind in ((beg,'begin'),(jump,'target'),(end,'end'))}
    ordinal = 1
    end_row = None
    while view[ordinal] is not None:
        row = view[ordinal]
        cmd = row['cmd']
        if cmd == 'End':
            end_row = ordinal
            break
        if cmd in commands:
            family, kind, has_begin = commands[cmd]
            param = row['param']
            group = key(param[1])
            entry = maps[family].setdefault(group, {'begin':0 if has_begin else None,'end':0,'targets':{}})
            if kind == 'begin' and has_begin:
                entry['begin'] = ordinal
            elif kind == 'end':
                entry['end'] = ordinal
            elif kind == 'target':
                entry['targets'][key(param[2])] = ordinal
        ordinal += 1
    return {'first_end':end_row, 'families':serialise(maps)}


def serialise(maps):
    result = {}
    for family, entries in maps.items():
        result[family] = []
        for group in sorted(entries, key=sortkey):
            item = entries[group]
            result[family].append({'group':encode_key(group), 'begin':item['begin'], 'end':item['end'],
                'targets':[{'option':encode_key(k),'ordinal':item['targets'][k]}
                           for k in sorted(item['targets'],key=sortkey)]})
    return result


def original_view_index(lua, story, head=None, group=None):
    lua.globals().storyFixture = story
    panel = lua.eval('setmetatable({sAvgId="test"},{__index=AvgPanel})')
    panel.RequireAndPreProcAvgConfig(panel, 'fixture', head or '', group)
    maps = {}
    for family, field in [('ordinary','tbChoiceTarget'),('phone','tbPhoneMsgChoiceTarget'),
                          ('major','tbMajorChoiceTarget'),('personality','tbPersonalityChoiceTarget')]:
        entries = panel[field] if family == 'phone' else panel[field]['test']
        converted = {}
        for k,v in entries.items():
            converted[key(k)] = {'begin':v['nBeginCmdId'], 'end':v['nEndCmdId'],
                                  'targets':{key(t):i for t,i in v['tbTargetCmdId'].items()}}
        maps[family] = converted
    return {'first_end':panel['END_CMD_ID'], 'families':serialise(maps)}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('story',type=Path)
    ap.add_argument('--panel',type=Path,default=PANEL)
    ap.add_argument('--head',default='')
    ap.add_argument('--group',default=None,help='optional group ID string, as passed to the original selector')
    ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args()
    lua=init_lua(a.panel)
    story=load_story(lua,a.story)
    index=index_view(select_view(lua,story,a.head,a.group))
    report={'schema':'avg-choice-targets-v1','story':str(a.story),
            'story_sha256':hashlib.sha256(a.story.read_bytes()).hexdigest(),
            'panel_sha256':hashlib.sha256(a.panel.read_bytes()).hexdigest(),
            'selection':{'head':a.head,'group':a.group},'lua_version':lua.eval('_VERSION'), **index,
            'limits':'Trusted Lua evaluation; four static choice families only. Group filtering uses source Lua. '
                     'No control-flow reachability, runtime history, UI or installed-build verification.'}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('indexed',sum(len(x) for x in index['families'].values()),'groups; first End:',index['first_end'])

if __name__=='__main__': main()
