#!/usr/bin/env python3
"""Probe original SetCharL2D with stubbed Unity assets, tweens and timers."""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    path = a.repo / 'Lua/Game/UI/Avg/Avg_2_L2DCtrl.lua'
    source = path.read_text(encoding='utf8')
    source = source[source.index('function Avg_2_L2DCtrl:SetCharL2D('):source.index('\nreturn Avg_2_L2DCtrl')]
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
      Avg_2_L2DCtrl={}; events={}; EventId={AvgResetSpeed="reset"}
      function emit(k, a, b, c) table.insert(events,{kind=k,a=a,b=b,c=c}) end
      EventManager={Hit=function(k,v) emit("event",k,v) end}
      CS={UnityEngine={LayerMask={NameToLayer=function(v) return v end}}}
      Ease={OutQuint="OutQuint",InQuint="InQuint"}; PanelId={AvgST="AvgST"}
      Settings={DESIGN_SCREEN_RESOLUTION_WIDTH=2160,DESIGN_SCREEN_RESOLUTION_HEIGHT=1080}
      Vector3=function(x,y,z) return {x=x,y=y,z=z} end
      indexOfPose=function(p) emit("pose",p); return 1 end
      AdjustMainRoleAvgCharId=function(x) return x end
      NovaAPI={SetCanvasWorldCamera=function() end}
      NovaAPIHotfix={PlayL2DAnim=function(_,name,loop,force) emit("animation",name,loop,force) end}
      function transform()
        local root={}; local emoji={GetComponent=function() return {} end}; local t={}
        function t:SetLayerRecursively(_) end
        function t:Find(path) if path=="root" then return root else return emoji end end
        function t:DOLocalMoveX(x,d)
          emit("move",x,d)
          return {SetUpdate=function(self,_) return self end,SetEase=function(self,e) emit("ease",e); return self end}
        end
        return t
      end
      instantiate=function() return {transform=transform()} end
      destroy=function(_) emit("destroy") end
      printError=function(path) emit("error",path) end
      function setup(missing)
        events={}
        local offset={GetOffsetData=function(_, panel, pose, use, x, y) emit("offset",panel,pose,use); return 1.5,10,20 end}
        local c={_panel={tbStageBgCtrl={{_mapNode={trL2D={},camera={}}}},tbAvgCharacter={avg1_103={},avg1_111={}}}}
        function c:LoadAsset(path) emit("load",path); if missing and string.find(path,missing,1,true) then return nil end; if string.sub(path,-6)==".asset" then return offset end; return {} end
        function c:AddTimer(_,seconds,callback,...) emit("timer",seconds); self.callback=callback end
        function c:_SetEmoji(id,_,emoji,sound) emit("emoji",id,emoji,sound) end
        return c
      end
    ''' + source)
    def plain(table):
        return [{k: table[i][k] for k in ('kind','a','b','c') if table[i][k] is not None} for i in range(1,len(table)+1)]
    method = lua.globals().Avg_2_L2DCtrl.SetCharL2D
    setup = lua.globals().setup
    cases=[]
    def run(name, c, params):
        lua.globals().events = lua.table()
        duration=method(c,lua.table_from(params))
        events=plain(lua.globals().events)
        cases.append({'case':name,'params':params,'return_duration':duration,'events':events})
        return duration,events
    c=setup(None)
    d,e=run('amber_enter_no_wait',c,['avg1_103',1,'none','',0])
    assert d==0 and any(x['kind']=='move' and x['a']==-5.4 and x['b']==0.75 for x in e)
    d,e=run('iris_enter_wait',c,['avg1_111',5,'none','',1])
    assert d==0.75 and any(x['kind']=='move' and x['a']==5.4 and x['b']==0.75 for x in e)
    d,e=run('amber_animation',c,['avg1_103',0,'none','presents_a',0])
    assert d==0 and any(x['kind']=='animation' and x['a']=='presents_a' for x in e)
    d,e=run('iris_emoji',c,['avg1_111',0,'avg_emoji_exclamation','',0])
    assert d==0 and any(x['kind']=='emoji' and x['b']=='avg_emoji_exclamation' for x in e)
    d,e=run('amber_exit_no_wait',c,['avg1_103',2,'none','',0])
    assert d==0 and any(x['kind']=='move' and x['b']==0.75 for x in e) and any(x['kind']=='timer' and x['a']==0.75 for x in e)
    c.callback(); assert c.mapCharL2DIns['avg1_103'] is None
    d,e=run('missing_prefab',setup('.prefab'),['avg1_103',1,'none','',1])
    assert d==-1 and any(x['kind']=='error' for x in e)
    d,e=run('missing_offset',setup('.asset'),['avg1_103',1,'none','',1])
    assert d==-1 and any(x['kind']=='error' for x in e)
    d,e=run('fractional_editor_duration',setup(None),['avg1_103',3,'none','',0.125])
    assert d==0.75 and any(x['kind']=='move' and x['a']==0 and x['b']==0.75 for x in e)
    d,e=run('absent_actor_update',setup(None),['avg1_103',0,'none','presents_a',1])
    assert d==0.75 and not any(x['kind']=='animation' for x in e)
    result={'schema':'char-live2d-source-probe-v1','source':str(path.relative_to(a.repo)),'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'lua_version':lua.eval('_VERSION'),'limitations':'Unity objects, offsets, cameras, tweens, timers and emoji implementation are stubs; no real animation or game rendering is exercised. Synthetic design dimensions and offset values.','cases':cases}
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(f'{len(cases)} Live2D command cases passed')

if __name__=='__main__':
    main()
