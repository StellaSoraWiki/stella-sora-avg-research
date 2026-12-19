#!/usr/bin/env python3
"""Probe source audio command dispatch with a recording Wwise stub."""
import hashlib,json
from pathlib import Path
from lupa import LuaRuntime

root=Path('/tmp/ss-lua-research/Lua/Game/UI/Avg')
source=root/'AvgPanel.lua'
s=source.read_text(encoding='utf8')
a=s.index('function AvgPanel:SetBGM('); b=s.index('\nfunction AvgPanel:SetSystemBgm(',a)
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute('''
AvgPanel={}; calls={}
WwiseAudioMgr={}
function WwiseAudioMgr:PostEvent(x) table.insert(calls,{'event',x}) end
function WwiseAudioMgr:SetState(x,y) table.insert(calls,{'state',x,y}) end
function WwiseAudioMgr:PlaySound(x) table.insert(calls,{'sound',x}) end
function WwiseAudioMgr:WwiseVoice_PlayInAVG(x) table.insert(calls,{'voice',x}) end
function WwiseAudioMgr:WwiseVoice_StopInAVG() table.insert(calls,{'stopvoice'}) end
'''+s[a:b])
run=lua.eval('''function()
 local p={}; local r={}
 calls={}; local t=AvgPanel.SetBGM(p,{0,'vol',0,'m135','none',0,false})
 assert(t==0 and calls[1][1]=='state' and calls[1][2]=='avg_track1' and calls[1][3]=='m135' and calls[2][2]=='avg_track1' and calls[3][2]=='vol'); r[1]='play and volume'
 calls={}; t=AvgPanel.SetBGM(p,{1,'vol',0,'','4000ms',2,true})
 assert(t==2 and calls[1][2]=='avg_track1_stop_fadeOut_4000ms'); r[2]='fade stop and wait'
 calls={}; t=AvgPanel.SetAudio(p,{1,'voice_key',-1,true})
 assert(t==-1 and p.bProcVoiceCallbackEvent==true and calls[1][2]=='voice_key'); r[3]='voice callback suspension'
 calls={}; p.bProcVoiceCallbackEvent=true; t=AvgPanel.SetAudio(p,{2,'',0,false})
 assert(t==0 and #calls==0 and p.bProcVoiceCallbackEvent==true); r[4]='empty stop name suppresses stop'
 calls={}; t=AvgPanel.SetAudio(p,{2,'any',0,false})
 assert(t==0 and calls[1][1]=='stopvoice' and p.bProcVoiceCallbackEvent==false); r[5]='named stop clears callback'
 return r
end''')
results=run()
output={'schema':'audio-command-check-v1','source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'lua_version':lua.eval('_VERSION'),'cases':[results[i] for i in range(1,len(results)+1)],
        'limits':'Mocked Wwise and Lua 5.5; no actual sound bank, playback, callback timing or installed game validation.'}
Path('research/tests/audio-command-results.json').write_text(json.dumps(output,indent=2)+'\n')
print(f'{len(results)} source audio command probes passed')
