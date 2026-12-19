#!/usr/bin/env python3
"""Execute the pinned panel scheduler with fake timers and selected handlers."""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime


def extract(src, a, b):
    return src[src.index(a):src.index(b, src.index(a))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    panel = args.repo / 'Lua/Game/UI/Avg/AvgPanel.lua'
    trans = args.repo / 'Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua'
    story = args.repo / 'Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua'
    ps, ts = panel.read_text(encoding='utf8'), trans.read_text(encoding='utf8')
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
AvgPanel={}; Avg_3_TransitionCtrl={}; DOTween={}; errors=0
function printLog(...) end
function printError(...) errors=errors+1 end
EventId={AvgClearTalk='clearTalk'}
EventManager={Hit=function(...) table.insert(events,{...}) end}
events={}
'''+extract(ps,'function AvgPanel:OnEvent_AvgSpeedUp(', '\nfunction AvgPanel:End(')+
    extract(ps,'function AvgPanel:Jump(', '\nfunction AvgPanel:SetGroupId(')+
    extract(ts,'function Avg_3_TransitionCtrl:SetTrans(', '\nfunction Avg_3_TransitionCtrl:_Done(')+'''
function new_panel(rows)
  local p=setmetatable({tbAvgCfg=rows, nCurIndex=1, nSpeedRate=1, mapProcFunc={}, trace={}}, {__index=AvgPanel})
  function p:AddTimer(count, interval, callback, autorun, destroy, scale, param)
    local t={interval=interval,callback=callback,speed=nil,cancelled=false}
    function t:SetSpeed(v) self.speed=v end
    function t:Cancel() self.cancelled=true end
    function t:Pause(v) self.paused=v end
    return t
  end
  local function add(name, fn) p.mapProcFunc[name]={ctrl=p,func=fn} end
  add('Wait', AvgPanel.Wait); add('Jump', AvgPanel.Jump)
  add('Probe', function(self,param) table.insert(self.trace,param[1]); return param[2] end)
  add('Reenter', function(self,param) self:RUN(); return -1 end)
  return p
end
function new_transition()
  local nodes,anim={},{}
  for i=1,6 do
    nodes[i]={SetActive=function(self,value) self.active=value end}
    anim[i]={SetTrigger=function(self,value) self.trigger=value end}
  end
  local t=setmetatable({_mapNode={tbAvgTrans=nodes,tbAvgTransAnim=anim,imgCurtain={gameObject={SetActive=function(self,value) self.active=value end}}}}, {__index=Avg_3_TransitionCtrl})
  function t:_LoadPreset_Transition() end
  function t:AddTimer(count,interval,callback,...) self.doneInterval=interval end
  function t:_Done() end
  return t
end
''')
    cases = lua.execute('''
local results={}
local function pass(s) table.insert(results,s) end
local p=new_panel({{cmd='Probe',param={'a',0}},{cmd='Probe',param={'b',1.5}},{cmd='Probe',param={'c',-1}}})
p:RUN(); assert(table.concat(p.trace)== 'ab' and p.nCurIndex==3 and p.timerWaiting.interval==1.5)
assert(p.timerWaiting.speed==1); p:_onWaitComplete(); assert(table.concat(p.trace)=='abc' and p.nCurIndex==4 and p.timerWaiting==nil)
pass('zero advances, positive arms timer, negative suspends after index increment')
p=new_panel({{cmd='Wait',param={0}},{cmd='Probe',param={'unexpected',-1}}})
p:RUN(); assert(p.nCurIndex==2 and p.timerWaiting==nil and #p.trace==0)
pass('zero explicit Wait suspends without creating timer')
p=new_panel({{cmd='Jump',param={3}},{cmd='Probe',param={'skipped',0}},{cmd='Probe',param={'target',-1}}})
p:RUN(); assert(table.concat(p.trace)=='target' and p.nCurIndex==4 and p.nJumpTarget==nil)
pass('jump target replaces incremented next index before dispatch')
p=new_panel({{cmd='Reenter',param={}}}); local previous=errors; p:RUN(); assert(errors==previous+1 and p.nCurIndex==2)
pass('reentrant RUN is rejected')
p=new_panel({{cmd='Wait',param={2}},{cmd='Probe',param={'end',-1}}}); p:RUN(); local old=p.timerWaiting
p:OnEvent_AvgSpeedUp(3); assert(old.speed==3 and DOTween.unscaledTimeScale==3)
p:RUN(); assert(old.cancelled and p.timerWaiting==nil and p.trace[1]=='end')
pass('speed updates wait timer and RUN cancels existing wait')
return results
''')
    rows = lua.execute(story.read_text(encoding='utf8'))
    run_fixture = lua.eval('''function(rows)
      local slice={}
      for i=520,530 do table.insert(slice,rows[i]) end
      local p=new_panel(slice); local tr=new_transition(); events={}
      local function add(name, f) p.mapProcFunc[name]={ctrl=p,func=f} end
      add('SetBg', function(self,a) table.insert(self.trace,'SetBg'); return 0 end)
      add('CtrlStage', function(self,a) table.insert(self.trace,'CtrlStage'); return 0 end)
      add('CtrlBg', function(self,a) table.insert(self.trace,'CtrlBg'); if a[14] == true and a[13] > 0 then return a[13] else return 0 end end)
      p.mapProcFunc.SetTrans={ctrl=tr,func=Avg_3_TransitionCtrl.SetTrans}
      p:RUN()
      assert(p.nCurIndex==6 and p.timerWaiting.interval==0.7 and tr.doneInterval==0.7)
      local aperture=events[#events]; assert(aperture[1]=='AVG_SetCameraAperture' and aperture[3]==0.5 and aperture[4]==true)
      p:_onWaitComplete(); assert(p.nCurIndex==8 and p.timerWaiting.interval==1.01)
      p:_onWaitComplete(); assert(p.nCurIndex==11 and p.timerWaiting.interval==0.6)
      p:_onWaitComplete(); assert(p.nCurIndex==12 and p.timerWaiting.interval==0.01)
      return {p.trace[1],p.trace[2],p.trace[3],p.trace[4],p.trace[5],p.trace[6],p.trace[7]}
    end''')
    fixture_trace = run_fixture(rows)
    names = [cases[i] for i in range(1, len(cases)+1)]
    names.append('Fleeting Glimmers 520–530: source transition and scheduler with stub scene handlers')
    result = {'schema':'scheduler-check-v1', 'lua_version':lua.eval('_VERSION'),
              'hashes':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (panel, trans, story)},
              'cases':[{'name':n,'passed':True} for n in names],
              'fixture_stub_trace':[fixture_trace[i] for i in range(1,len(fixture_trace)+1)],
              'limits':'Actual Lua RUN, Wait, Jump, speed and SetTrans execute with fake timers, animations, and scene handlers; timer passage, engine rendering, input, concurrency and installed build are not verified.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f'{len(names)} scheduler checks passed')


if __name__ == '__main__':
    main()
