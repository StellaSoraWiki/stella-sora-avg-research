#!/usr/bin/env python3
"""Exercise the pinned Lua portrait switch method with controlled Unity stubs."""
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
    path = args.repo / 'Lua/Game/UI/Avg/Avg_2_CharCtrl.lua'
    source = path.read_text(encoding='utf8')
    start = source.index('function Avg_2_CharCtrl:_SwitchPortrait(')
    end = source.index('\nfunction Avg_2_CharCtrl:OnEvent_ClearAllChar', start)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''Avg_2_CharCtrl={}; Vector3={one="one",zero="zero"};
      Ease={InSine="InSine", OutSine="OutSine"}; events={};
      local function emit(kind, target, value, duration)
        table.insert(events,{kind=kind,target=target and target.name,value=value,duration=duration})
      end
      NovaAPI={
        SetSpriteRendererColor=function(o,c) emit("color",o,c) end,
        SetSpriteRendererSprite=function(o,s) o.sprite=s; emit("sprite",o,s) end,
        SpriteRendererDoColor=function(o,c,d)
          emit("tween",o,c,d)
          return {SetUpdate=function(self,_) return self end,SetEase=function(self,e) emit("ease",o,e); return self end}
        end}
      function prepare()
        events={}; local panel={GetAvgCharReuseRes=function(_,id) return id end};
        local ctrl={_panel=panel,mapPresetColor={normal="normal",invisible="invisible"},
          GetAvgPortrait=function(_,id,body,face)
            table.insert(events,{kind="load",id=id,body=body,face=face})
            return "body:"..body,"face:"..face,"pos","scale","black"
          end}
        local function sprite(n) return {name=n,sprite="old:"..n,transform={localScale="one"}} end
        local state={sBody="a",sFace="002",sprBodyA=sprite("bodyA"),sprBodyB=sprite("bodyB"),
          sprFaceA=sprite("faceA"),sprFaceB=sprite("faceB"),sprBlack=sprite("black")}
        return ctrl,state
      end
    ''' + source[start:end])
    prepare = lua.globals().prepare
    method = lua.globals().Avg_2_CharCtrl._SwitchPortrait

    def run(name, body, face, duration):
        ctrl, state = prepare()
        method(ctrl, state, 'avg1_160', body, face, duration)
        events = []
        log = lua.globals().events
        for i in range(1, len(log)+1):
            e = log[i]
            events.append({key: e[key] for key in ('kind','target','value','duration','id','body','face') if e[key] is not None})
        return {'case': name, 'body': state.sBody, 'face': state.sFace, 'events': events}

    cases = [run('no_change', None, None, 1), run('same_face', None, '002', 1),
             run('face_change_positive', None, '003', 2), run('face_change_zero', None, '003', 0),
             run('body_change_default_face', 'b', None, 5)]
    assert not cases[0]['events'] and not cases[1]['events']
    tweens = [e for e in cases[2]['events'] if e['kind'] == 'tween']
    assert len(tweens) == 2 and all(e['duration'] == 0.33 for e in tweens)
    assert not [e for e in cases[3]['events'] if e['kind'] == 'tween']
    assert cases[4]['body'] == 'b' and cases[4]['face'] == '002'
    assert len([e for e in cases[4]['events'] if e['kind'] == 'tween']) == 4
    result = {'schema': 'portrait-switch-probe-v1', 'source': str(path.relative_to(args.repo)),
              'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'lua_version': lua.eval('_VERSION'),
              'limitations': 'Unity renderers, tweens and asset loading are stubs; only method control flow is probed.', 'cases': cases}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf8')
    print(f'{len(cases)} portrait switch cases passed')


if __name__ == '__main__':
    main()
