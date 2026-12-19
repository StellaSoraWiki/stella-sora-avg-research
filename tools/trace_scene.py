"""Replay trusted, linear AVG stories against the pinned scheduler and selected handlers."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from lupa import LuaRuntime, lua_type
from dialogue_pages import segment_pages

METHODS = {
    'AvgPanel': 'RUN Wait _onWaitComplete Comment SetBGM SetAudio Clear GetAvgCharReuseRes',
    'Avg_2_CharCtrl': ('PosPercentToV2 ParseTargetPos LoadPresetShake LoadPresetEnter LoadPresetExit '
                       '_SwitchPortrait _SetShake _SetExit SetChar CtrlChar SetCharHead CtrlCharHead'),
    'Avg_3_TransitionCtrl': 'SetTrans _Done',
    'Avg_1_BgCtrl': 'PlayCharHeadFrameAnim',
}


def plain(t):
    if lua_type(t) != 'table':
        return t
    keys = list(t.keys())
    if keys and all(type(k)==int and k>0 for k in keys):
        return [plain(t[i]) for i in range(1,max(keys)+1)]
    return {str(k):plain(t[k]) for k in keys}


def trace(story, avg, clips, start, hold, overrides, width):
    lua = LuaRuntime()
    g = lua.globals()
    sources = {}
    def read(path):
        raw = path.read_bytes()
        sources[path.name] = hashlib.sha256(raw).hexdigest()
        return raw.decode('utf-8-sig')
    for cls, names in METHODS.items():
        text = read(avg/(cls+'.lua'))
        g[cls] = lua.table()
        for name in names.split():
            begin = text.index('function '+cls+':'+name+'(')
            end = text.index('\nend',begin)+4
            lua.execute(text[begin:end])
    g.presets = lua.execute(read(avg/'AvgPreset.lua'))
    characters=lua.execute(read(story.parent.parent/'Preset/AvgCharacter.lua'))
    g.characterPreset=lua.table_from({c.id:c for c in characters.values()})
    g.Settings = lua.table_from(dict(DESIGN_SCREEN_RESOLUTION_WIDTH=2160,
        DESIGN_SCREEN_RESOLUTION_HEIGHT=1080,CURRENT_CANVAS_FULL_RECT_WIDTH=width))
    versions = json.loads(read(clips))
    common = set.intersection(*(set(v['clips']) for v in versions))
    g.clipLengths = lua.table_from({k:versions[0]['clips'][k]['seconds'] for k in common
        if len({v['clips'][k]['seconds'] for v in versions})==1})
    g.defaultHold = hold
    g.holds = lua.table_from(overrides)
    def pages(p):
        text = p[8] or p[3]
        if p[1] in (3,8):
            m=re.search(r'==A([0-9.]+)==',text)
            if not m:
                raise ValueError('Unmodeled subtitle duration')
            entries=[dict(kind='Subtitle',text=text.replace(m[0],''),auto=float(m[1]))]
        else:
            entries=segment_pages(text,p[1])
            if any(e['kind']!='Wait' for e in entries[:-1]):
                raise ValueError('Multiple externally advanced pages need separate gate inputs')
        return lua.table_from(entries,recursive=True)
    g.readPages = pages
    events, checkpoints = [], {}
    def capture(ev,p,actors,stages,talk,main):
        row=ev.row
        entry=plain(ev)
        entry['param']=plain(p) or []
        for k in ('layers','audio','changes'):
            if not entry[k]:
                del entry[k]
        events.append(entry)
        if row==start or (row>=start and (ev.wait is not None or ev.cmd=='End')):
            cast={}
            for name,a in actors.items():
                item={k:plain(a[k]) for k in ('resource','sBody','sFace','stage','head','fields','lastShake') if a[k]!=None}
                if a.fade and a.fade.layers[1].finish>ev.at:
                    item['fade']=plain(a.fade)
                cast[name]=item
            checkpoints[str(row)]=dict(at=ev.at,actors=cast,stages=plain(stages),
                                       dialogue=plain(talk),lastMainRoleRequest=plain(main))
    g.capture=capture
    lua.execute(read(Path(__file__).with_name('scene_trace.lua')))
    rows=lua.execute(read(story))
    g.replay(rows)
    if str(start) not in checkpoints:
        raise ValueError('Start row unreachable')
    zero=checkpoints[str(start)]['at']
    for event in events:
        event['relativeUs']=event['at']-zero
    return dict(schema='avg-linear-trace-v1',sources=sources,lua=lua.eval('_VERSION'),
        clock='integer microseconds; deadlines before next row on ties; speed 1',
        profile=dict(start=start,zeroUs=zero,canvasWidth=width,externalHoldSeconds=hold,overrides=overrides),
        limits=['Trusted linear English stories only. Unprocessed text and role IDs.',
                'Synthetic external gates. No reveal, voice or actual player input.',
                'Recorded property requests and targets. No shader, audio, FX lifetime or tween sampling.',
                'Main-role requests separated from sprite actor pool. Stage reset and mask geometry unmodeled.'],
        events=events,checkpoints=checkpoints)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('story',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--avg',type=Path,default=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg'))
    ap.add_argument('--clips',type=Path,default=Path('research/assets/avg-clip-times.json'))
    ap.add_argument('--start',type=int,default=1)
    ap.add_argument('--hold',type=float,required=True)
    ap.add_argument('--overrides',type=Path)
    ap.add_argument('--width',type=int,default=2160)
    a=ap.parse_args()
    overrides=json.loads(a.overrides.read_text()) if a.overrides else {}
    if any(not math.isfinite(v) or v<0 for v in [a.hold,*overrides.values()]):
        ap.error('Holds must be finite and nonnegative')
    result=trace(a.story,a.avg,a.clips,a.start,a.hold,overrides,a.width)
    a.output.write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print(len(result['events']),'events',len(result['checkpoints']),'checkpoints')
