#!/usr/bin/env python3
"""Probe selected transition, intertitle, and video handlers from pinned Lua."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    commit = subprocess.check_output(
        ["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != SOURCE_COMMIT:
        raise SystemExit(f"expected source commit {SOURCE_COMMIT}, got {commit}")
    source_path = args.repo / "Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua"
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8-sig")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
      Avg_3_TransitionCtrl = {}
      PanelId = {AvgST=1, AvgEditor=2}
      EventId = {AvgClearTalk='clearTalk', AvgClearAllChar='clearChars', AvgResetSpeed='resetSpeed',
        AvgAllMenuBtnEnable='menuButtons', AvgClearStage='clearStage', AvgMarkLog='markLog'}
      AllEnum = {AvgLogType={Voiceover=8}, UI_SORTING_ORDER={ProVideo=900}}
      Settings = {DESIGN_SCREEN_RESOLUTION_HEIGHT=1080}
      Ease = {Linear='ease-linear'}
      Vector2 = setmetatable({zero={x=0,y=0}}, {__call=function(_,x,y) return {x=x,y=y} end})
      function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
      function dotween_callback_handler(self, callback) return callback end
      function ProcAvgTextContent(text, language) return 'processed:' .. text end
      logs, sounds, events = {}, {}, {}
      function EventManager_Hit(id, ...)
        local values={...}
        table.insert(events, {id=id, data=values[1], values=values})
      end
      EventManager = {
        Hit=EventManager_Hit,
        Add=function(name, owner, callback) table.insert(events, {id='add:' .. name, callback=callback}) end,
        Remove=function(name, owner, callback) table.insert(events, {id='remove:' .. name}) end
      }
      WwiseAudioMgr = {
        WwiseVoice_StopInAVG=function(self) table.insert(sounds, 'stop-voice') end,
        PostEvent=function(self,name) table.insert(sounds, name) end
      }
      GamepadUIManager = {ClearSelectedUI=function() table.insert(events, {id='clearGamepad'}) end}
      local function tween()
        local t={}
        function t:SetUpdate(v) self.update=v; return self end
        function t:SetEase(v) self.ease=v; return self end
        return t
      end
      NovaAPI = {
        SetImageColor=function(node,value) node.color=value end,
        ImageDoColor=function(node,value,duration,unscaled)
          node.targetColor=value; node.colorDuration=duration; return tween()
        end,
        SetUIEffectAndTransition=function(node,a,b,c) node.preset={a,b,c} end,
        GetAnimClipLength=function(anim,names) return 1.25 end,
        SetTMPText=function(node,value) node.text=value end,
        GetCanvasSortingOrder=function(canvas) return canvas.order end,
        SetCanvasSortingOrder=function(canvas,value) canvas.order=value end
      }
      local function make_node()
        return {SetActive=function(self,value) self.active=value end}
      end
      local function make_transition_node()
        local n=make_node()
        n.gameObject=make_node()
        return n
      end
      local function make_animator()
        return {SetTrigger=function(self,value) self.trigger=value end,
          Play=function(self,value) self.played=value end}
      end
      function make_controller(panel_id)
        local trans, anims={},{}
        for i=1,6 do trans[i]=make_node(); anims[i]=make_animator() end
        local c={
          nFilmHeight=0, timers={},
          _panel={nCurLanguageIdx=2, tbAvgPreset={Transition={{'default',{'mat','mask','ease','mapped-mask'}}}},
            RUN=function(self) self.runCount=(self.runCount or 0)+1 end},
          gameObject=make_node(), canvas={order=42},
          AVProVideoGUICtrl={SetParam=function(self,value,active) self.param=value; self.active=active end,
            FadeIn=function(self) self.fadedIn=true end},
          _mapNode={
            rtFilmMode={rect={height=1080},gameObject=make_node()},
            rtUpMask={DOSizeDelta=function(self,value,duration) self.target=value; self.duration=duration; return tween() end},
            rtDownMask={DOSizeDelta=function(self,value,duration) self.target=value; self.duration=duration; local t=tween(); self.lastTween=t; return t end},
            imgCurtain=make_transition_node(), eft={enabled=false,effectFactorTr=0,
              DOEffectAndTransitionFade=function(self,value,duration) self.fadeTarget=value; self.fadeDuration=duration; return tween() end},
            tbAvgTrans=trans, tbAvgTransAnim=anims,
            goWordTrans=make_node(), animWordTrans=make_animator(), tmpWordTrans_L={}, tmpWordTrans_R={}
          },
          _panelId=panel_id
        }
        function c:GetPanelId() return self._panelId end
        function c:AddTimer(...) self.timers[#self.timers+1]={...}; return self.timers[#self.timers] end
        function c:GetAvgStageEffect(name) self.requestedEffect=name; return 'texture:' .. name end
        return setmetatable(c,{__index=Avg_3_TransitionCtrl})
      end
    ''')
    names = (
        "_CalcFilmBlackEdgeHeight", "_LoadPreset_Transition", "_SetUIEffectAndTransition",
        "SetFilm", "SetTrans", "_Done", "SetWordTrans", "_WordTransDone", "PlayVideo",
        "_PlayVideoStart", "OnEvent_VideoStart", "OnEvent_VideoFinished", "_PlayVideoEnd", "_GoOn",
    )
    for name in names:
        lua.execute(method(source, f"function Avg_3_TransitionCtrl:{name}("))

    result = lua.execute('''
      local function eq(a,b,label) assert(a==b, label .. ': ' .. tostring(a) .. ' != ' .. tostring(b)) end
      local function close(a,b,label) assert(math.abs(a-b)<0.00001, label .. ': ' .. tostring(a) .. ' != ' .. tostring(b)) end

      local c=make_controller(1)
      close(Avg_3_TransitionCtrl.SetFilm(c, {0,'Linear',1.5,true}), 1.5, 'film entry wait')
      close(c.nFilmHeight, 136, 'film mask height at synthetic 1080 canvas')
      eq(c._mapNode.rtFilmMode.gameObject.active,true,'film overlay activated')
      eq(c._mapNode.rtUpMask.sizeDelta.x,0,'film entry starts with zero bars')
      close(c._mapNode.rtUpMask.target.y,136,'film entry target height')
      eq(c._mapNode.rtUpMask.duration,1.5,'film duration')
      c=make_controller(1)
      eq(Avg_3_TransitionCtrl.SetFilm(c, {1,'Linear',0.7,false}),0,'nonwaiting film exit returns zero')
      close(c._mapNode.rtUpMask.sizeDelta.y,136,'film exit starts covered')
      eq(c._mapNode.rtUpMask.target.y,0,'film exit ends uncovered')
      c._mapNode.rtDownMask.lastTween.onComplete()
      eq(c._mapNode.rtFilmMode.gameObject.active,false,'film exit hides overlay on completion')

      events={}
      c=make_controller(1)
      local wait=Avg_3_TransitionCtrl.SetTrans(c, {0,0,'0','Linear',true,true,0.75,true,'default'})
      close(wait,0.75,'black curtain wait')
      eq(c._mapNode.imgCurtain.gameObject.active,true,'black curtain activated')
      close(c._mapNode.imgCurtain.targetColor.a,1,'black curtain opacity target')
      eq(c.timers[1][2],0.75,'black curtain completion timer')
      eq(events[1].id,'clearTalk','talk clear is immediate')
      eq(events[2].id,'AVG_SetCameraAperture','camera aperture event')
      eq(events[2].values[2],0.75,'aperture receives supplied duration')
      Avg_3_TransitionCtrl._Done(c,nil,{true,0})
      eq(events[3].id,'clearChars','character clear follows timer')

      events={}
      c=make_controller(1)
      local builtIn=Avg_3_TransitionCtrl.SetTrans(c, {0,7,'0','Linear',false,false,9,false,'default'})
      close(builtIn,0.4,'built-in style overrides supplied duration')
      eq(c._mapNode.tbAvgTransAnim[6].trigger,'tIn','style seven uses sixth transition animator')
      eq(c.timers[1][2],0.4,'built-in style completion timer')
      eq(events[1].id,'AVG_SetCameraAperture','built-in camera aperture event')
      eq(events[1].values[2],9,'camera aperture sees original duration')
      eq(events[1].values[3],true,'built-in transition forces wait before aperture event')

      events={}
      c=make_controller(1)
      local wordWait=Avg_3_TransitionCtrl.SetWordTrans(c, {'Epilogue',0,true})
      close(wordWait,1.25,'word transition default duration')
      eq(c._mapNode.tmpWordTrans_L.text,'processed:Epilogue','left narration text')
      eq(c._mapNode.tmpWordTrans_R.text,'processed:Epilogue','right narration text')
      eq(c._mapNode.goWordTrans.active,true,'word transition visible')
      eq(c._mapNode.animWordTrans.played,'wordTrans_in','word transition animation')
      eq(c.timers[1][2],1.25,'word transition hide timer')
      eq(events[1].id,'markLog','voiceover history event')
      eq(events[1].data.nType,8,'voiceover history type')
      eq(events[1].data.sContent,'processed:Epilogue','voiceover history content')
      Avg_3_TransitionCtrl._WordTransDone(c)
      eq(c._mapNode.goWordTrans.active,false,'word transition hidden after clip')
      c=make_controller(1)
      eq(Avg_3_TransitionCtrl.SetWordTrans(c, {'Epilogue',2,false}),0,'nonwaiting word transition returns zero')
      eq(c.timers[1][2],1.25,'nonwaiting word transition still hides at clip duration')

      events={}; sounds={}
      c=make_controller(1)
      c.SetTrans=function(self,params)
        self.transCalls=self.transCalls or {}
        self.transCalls[#self.transCalls+1]={table.unpack(params)}
        return 0.75
      end
      eq(Avg_3_TransitionCtrl.PlayVideo(c, {1,'fx_video','Linear','key-x',true,true,1.2,'CH04ED/CH04ED'}),-1,'video suspends scheduler')
      eq(c.transCalls[1][1],0,'video first closes curtain')
      eq(c.transCalls[1][2],1,'video style field mapping')
      eq(c.transCalls[1][9],'key-x','video preset field mapping')
      eq(c.timers[1][2],0.75,'video starts after transition duration')
      eq(c.timers[1][7],'CH04ED/CH04ED','video resource reaches timer')
      eq(c.canvas.order,900,'video raises canvas sorting order')
      eq(events[1].id,'resetSpeed','video resets speed')
      eq(events[2].id,'menuButtons','video disables menu buttons')
      eq(sounds[1],'stop-voice','video stops voice')
      eq(sounds[2],'avg_track1_stop','video stops track one')
      Avg_3_TransitionCtrl._PlayVideoStart(c,nil,'CH04ED/CH04ED')
      eq(c.AVProVideoGUICtrl.param[1],'CH04ED/CH04ED','video resource passed to AVPro')
      eq(c.AVProVideoGUICtrl.fadedIn,true,'AVPro fade-in requested')
      Avg_3_TransitionCtrl.OnEvent_VideoStart(c)
      eq(c.transCalls[2][1],1,'video start opens transition')
      eq(c.transCalls[2][5],false,'video start suppresses character clear')
      Avg_3_TransitionCtrl.OnEvent_VideoFinished(c)
      eq(c.transCalls[3][1],0,'video finish closes transition')
      Avg_3_TransitionCtrl._PlayVideoEnd(c)
      eq(c.AVProVideoGUICtrl.param,nil,'video player cleared after finish')
      eq(c.transCalls[4][1],1,'post-video reveal transition')
      eq(c._panel.runCount,1,'main story RUN called after video finish')
      Avg_3_TransitionCtrl._GoOn(c)
      eq(c.tbTransForVideo,nil,'video transition state cleared')
      eq(c.canvas.order,42,'canvas sorting order restored')
      eq(events[#events-1].id,'resetSpeed','story speed restored')
      eq(events[#events].id,'menuButtons','menu buttons restored')

      return {
        cases={
          'film bars enter/exit, derived mask height, wait return, and exit completion',
          'black curtain transition, wait timing, immediate talk clear, and delayed character clear',
          'built-in style 7 animation, fixed duration, forced wait, and original camera-aperture duration',
          'word transition text, default clip timing, voiceover history, and nonwaiting hide',
          'video setup, pre-transition suspension, AVPro start, transition callbacks, resume, and state restore'
        },
        caveat='Lua source methods with mocked Unity nodes, tweens, events, canvas, text, audio, gamepad, and AVPro services'
      }
    ''')
    payload = {
        "cases": [result["cases"][i] for i in range(1, len(result["cases"]) + 1)],
        "caveat": result["caveat"],
        "source": {
            "commit": commit,
            "path": "Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua",
            "sha256": hashlib.sha256(source_bytes).hexdigest(),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
