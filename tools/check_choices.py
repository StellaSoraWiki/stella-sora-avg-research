#!/usr/bin/env python3
"""Exercise pinned ordinary-choice Lua methods with recorded UI stubs and one real fixture."""
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime

root = Path('/tmp/ss-lua-research/Lua/Game/UI/Avg')
ctrl = root / 'Avg_7_ChoiceCtrl.lua'
panel = root / 'AvgPanel.lua'
fixture = root / '_en/Config/STsp_13_02.lua'
c = ctrl.read_text(encoding='utf-8')
p = panel.read_text(encoding='utf-8')
segment = c[c.index('function Avg_7_ChoiceCtrl:SetChoiceBegin('):c.index('\nfunction Avg_7_ChoiceCtrl:RestoreAll(')]
panel_segment = p[p.index('function AvgPanel:SetChoiceJumpTo('):p.index('\nfunction AvgPanel:SetPhoneMsgChoiceJumpTo(')]
lua = LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
Avg_7_ChoiceCtrl={}; AvgPanel={}; events={}
function table.indexof(t, v) for i,x in ipairs(t) do if x==v then return i end end return 0 end
EventId=setmetatable({}, {__index=function(_,k) return k end})
EventManager={Hit=function(...) table.insert(events,{...}) end}
AllEnum={Language={CN='CN', JP='JP'}}
NovaAPI={SetCanvasGroupInteractable=function() end, SetCanvasGroupBlocksRaycasts=function() end,
  SetScreenSleepTimeout=function() end, SetText_RubyTMP=function() end}
GamepadUIManager={SetNavigation=function() end}
function ProcAvgTextContent(x) return x end
function make_ctrl()
 local active={SetActive=function() end}
 local o={_panel={sTxtLan='EN',sVoLan='JP',bIsPlayerMale=false},
   _mapNode={goM=active,goR=active,goL=active,canvasGroup={gameObject=active}},
   tbChoiceData={},tbTotalChoiceCount={},tbSelectBtnObj={},observed={}}
 function o:_SetMask(x) self.mask=x end
 function o:ResetGamepadUI() end
 function o:SelectChoiceBtn() end
 function o:_Set(i,v,s,text,delay) self.observed[i]={visible=v,selected=s,text=text,delay=delay} end
 setmetatable(o,{__index=Avg_7_ChoiceCtrl})
 return o
end
''' + segment + '\n' + panel_segment)
run = lua.eval('''function(fixture)
 local results={}
 local function rec(name) results[#results+1]=name end
 local row, ordinal
 for i,v in ipairs(fixture) do if v.cmd=='SetChoiceBegin' then row=v; ordinal=i; break end end
 assert(row and ordinal)
 local o=make_ctrl(); events={}; assert(o:SetChoiceBegin(row.param)==-1)
 assert(o.sCurChoiceGroupId=='1' and o.nType==1 and o.mask==true)
 assert(o.observed[1].text=='This is seriously impressive!' and o.observed[1].visible)
 assert(o.observed[2].text=='' and not o.observed[2].visible and o.tbTotalChoiceCount['1']==1)
 rec('real fixture: first choice, text, empty option and count at row '..ordinal)
 local param={'g',1,{0,1,2,0},{'cn1','cn2','cn3',''},0,0,'','','','',{'cm1','cm2','cm3',''},'',{'jp1','jp2','jp3',''},{'jm1','jm2','jm3',''}}
 o=make_ctrl(); o.tbChoiceData.g={1,2,4}; events={}; o:SetChoiceBegin(param)
 assert(o.mask==false and o.observed[1].visible and o.observed[1].selected)
 assert(o.observed[2].visible and o.observed[2].selected and o.observed[3].visible)
 assert(not o.observed[4].visible and o.tbTotalChoiceCount.g==3)
 assert(o.observed[1].text=='jp1')
 rec('visibility, previous selections, mask and nonempty count')
 o=make_ctrl(); o.tbChoiceData.g={1,2}; o:SetChoiceBegin(param)
 assert(not o.observed[3].visible) -- option 4 must have been chosen even though its text is empty
 rec('type 2 checks all other option indices, including empty options')
 o=make_ctrl(); o._panel.bIsPlayerMale=true; o:SetChoiceBegin(param); assert(o.observed[1].text=='jm1')
 o._panel.sVoLan='CN'; o:SetChoiceBegin(param); assert(o.observed[1].text=='cm1')
 o._panel.sTxtLan='CN'; o:SetChoiceBegin(param); assert(o.observed[1].text=='cn1')
 o._panel.sVoLan='JP'; o:SetChoiceBegin(param); assert(o.observed[1].text=='jp1')
 rec('locale, voice language and gender fallback')
 local calls={}; o._panel.SetChoiceRollover=function(_,g) calls[#calls+1]='end:'..g end
 o._panel.SetChoiceRollback=function(_,g) calls[#calls+1]='begin:'..g end
 o.tbChoiceData.g={1,2}; o.tbTotalChoiceCount.g=3
 assert(o:SetChoiceRollback({'g',1})==0 and calls[#calls]=='begin:g')
 o.tbChoiceData.g={1,2,3}; o:SetChoiceRollback({'g',1}); assert(calls[#calls]=='end:g')
 o:SetChoiceRollback({'g',0}); assert(calls[#calls]=='begin:g')
 o:SetChoiceRollover({'g'}); assert(calls[#calls]=='end:g')
 assert(o:SetChoiceEnd({'g'})==0 and o:SetChoiceJumpTo({'g','1'})==0)
 rec('rollback and rollover paths')
 local panel={sAvgId='story',tbChoiceTarget={story={g={nBeginCmdId=4,nEndCmdId=19,tbTargetCmdId={['1']=7,[2]=8}}}},runs=0}
 function panel:RUN() self.runs=self.runs+1 end
 AvgPanel.SetChoiceJumpTo(panel,'g',1); assert(panel.nCurIndex==7 and panel.runs==1)
 AvgPanel.SetChoiceJumpTo(panel,'g',2); assert(panel.nCurIndex==nil and panel.runs==2)
 AvgPanel.SetChoiceRollback(panel,'g'); assert(panel.nJumpTarget==4)
 AvgPanel.SetChoiceRollover(panel,'g'); assert(panel.nJumpTarget==19)
 AvgPanel.SetChoiceJumpTo(panel,'missing',1); assert(panel.runs==2)
 rec('panel uses string option keys and immediate RUN; pending rollback/rollover')
 return results
end''')
fixture_table = lua.execute(fixture.read_text(encoding='utf-8'))
results = run(fixture_table)
out = {'schema':'ordinary-choice-source-probe-v1','sources':{str(path.relative_to(root)):hashlib.sha256(path.read_bytes()).hexdigest() for path in (ctrl,panel,fixture)},'lua_version':lua.eval('_VERSION'),'cases':[results[i] for i in range(1,len(results)+1)],'limits':'Original selected source methods; mocked UI, events and scheduler; no Unity animation, actual input, complete preprocessing or installed-game verification.'}
Path('research/tests/choice-results.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
print(f'{len(results)} ordinary choice source probes passed')
