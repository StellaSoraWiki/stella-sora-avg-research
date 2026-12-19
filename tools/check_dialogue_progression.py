#!/usr/bin/env python3
"""Probe original page completion, advance click, subtitle and SetGoOn methods."""
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime

path=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua')
s=path.read_text(encoding='utf8')
def extract(start,end):
    a=s.index('function Avg_4_TalkCtrl:'+start+'(')
    b=s.index('\nfunction Avg_4_TalkCtrl:'+end+'(',a)
    return s[a:b]
source='\n'.join([extract('OnBtnClick_GoOn','_PlayPageSound'),extract('_ParagraphDone','_JointContentEx'),
                  extract('_SubtitleDone','_ProcAlphaCombine'),extract('SetGoOn','SetMainRoleTalk')])
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('''Avg_4_TalkCtrl={}; PanelId={AvgST=1}; AUTO_PLAY_WAITING_DEFAULT=3
NovaAPI={SetText_RubyTMP=function() end}; WwiseAudioMgr={WwiseVoice_StopInAVG=function() end}
function mk()
 local o={tbPage={{'first','Wait'},{'second','Paragraph'}},nPageIndex=1,nCurTalkType=0,
  sNone='',sPartialContent='',nClearType=0,_mapNode={rubyTMP_ContentElement={}},log={}}
 setmetatable(o,{__index=Avg_4_TalkCtrl})
 local function record(name) return function(self,...) self.log[#self.log+1]={name,...} end end
 o._SetBtnEnable=record('buttons'); o._SetScrollable=record('scrollable'); o._SetWaitingVisible=record('waiting')
 o._ProcAlphaCombine=record('combine'); o._RunNextCmd=record('run'); o._ClearTalk=record('clear')
 o._PlayPageSound=record('sound'); o._ProcParagraph=record('paragraph'); o.ResetGamepadUI=record('gamepad')
 o._StartTimerAutoPlayWaiting=record('auto'); o._ResetWaitingPos=record('reset_waiting')
 o._PauseTimerAutoPlayWaiting=record('pause_auto')
 o.GetPanelId=function() return 1 end
 return o
end
'''+source)
run=lua.eval('''function()
 local results={}; local function pass(s) results[#results+1]=s end
 local o=mk(); o:_ParagraphDone()
 assert(o.nPageIndex==1 and o.log[1][1]=='waiting' and o.log[1][2]==false)
 assert(o.log[2][1]=='buttons' and o.log[2][2]==false and o.log[3][1]=='combine' and o.log[3][2]==false and o.log[4][1]=='run')
 assert(o:SetGoOn({})==-1 and o.nPageIndex==2 and o.log[5][1]=='paragraph' and o.log[6][1]=='gamepad')
 pass('Wait page resumes story; SetGoOn advances page')
 o=mk(); o.bNeedWaitVoiceFinish=true; o.timerVoicePlayWaiting={}; o:_ParagraphDone()
 assert(#o.log==2 and o.log[1][1]=='buttons' and o.log[1][2]==false and o.log[2][1]=='scrollable')
 pass('pending required voice blocks completed text')
 o=mk(); o.tbPage[1][2]='Break'; o:OnBtnClick_GoOn()
 assert(o.nPageIndex==2 and o.log[1][1]=='combine' and o.log[1][2]==false and o.log[3][1]=='paragraph')
 pass('click on Break advances to following page')
 o=mk(); o.nPageIndex=2; o:OnBtnClick_GoOn()
 assert(o.tbPage==nil and o.nPageIndex==nil and o.log[1][1]=='combine' and o.log[1][2]==true and o.log[#o.log][1]=='run')
 pass('click on final Paragraph clears page state and resumes story')
 o=mk(); local killed=false; o.twDOText={Kill=function(_,complete) killed=complete end}
 o:OnBtnClick_GoOn(); assert(killed and o.twDOText==nil and o.nPageIndex==1 and #o.log==0)
 pass('click during text tween requests completion and returns (callback stubbed)')
 o=mk(); o.tbPage[1][2]='Subtitle'; o.bIsAutoPlaying=true; o:_SubtitleDone(nil,nil)
 assert(o.log[1][1]=='buttons' and o.log[1][2]==true and o.log[2][1]=='auto' and o.log[2][2]==3)
 pass('subtitle completion enables input and starts default auto timer')
 o=mk(); o.tbPage[1][2]='Paragraph'; assert(o:SetGoOn({})==-1 and o.nPageIndex==1 and #o.log==0)
 pass('SetGoOn outside Wait still returns suspension without advancing')
 return results
end''')
r=run();out={'schema':'avg-dialogue-progression-probe-v1','source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
 'lua_version':lua.eval('_VERSION'),'cases':[r[i] for i in range(1,len(r)+1)],
 'limits':'Original methods with recorded UI, timer and scheduler stubs; no actual tween callbacks, real time, audio, input races or installed-game verification.'}
Path('research/tests/dialogue-progression-results.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
print(len(r),'dialogue progression probes passed')
