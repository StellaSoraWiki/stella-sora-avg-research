#!/usr/bin/env python3
"""Probe selected intro and scene-heading methods from the pinned Lua source."""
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
    source_path = args.repo / "Lua/Game/UI/Avg/Avg_6_MenuCtrl.lua"
    editor_path = args.repo / "Lua/Game/UI/Avg/AvgEditorQuickPreview.lua"
    source_bytes = source_path.read_bytes()
    editor_bytes = editor_path.read_bytes()
    source = source_bytes.decode("utf-8-sig")
    editor = editor_bytes.decode("utf-8-sig")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
      Avg_6_MenuCtrl = {}
      AvgEditorQuickPreview = {}
      PanelId = {AvgEditor=99}
      EventId = {AvgSkip='avgSkip', AvgTryResume='avgTryResume', TemporaryBlockInput='blockInput', DoTweenPauseAll='pauseEvent'}
      Settings = {DESIGN_SCREEN_RESOLUTION_HEIGHT=1080, RENDERTEXTURE_SIZE_FACTOR=0.5}
      Vector3 = function(x,y,z) return {x=x,y=y,z=z} end
      Vector2 = function(x,y) return {x=x,y=y} end
      events = {}
      function EventManager_Hit(id, value) table.insert(events, {id=id, value=value}) end
      EventManager = {Hit=EventManager_Hit}
      DOTween = {PauseAll=function() table.insert(events, {id='tweenPause'}) end,
        PlayAll=function() table.insert(events, {id='tweenPlay'}) end}
      GamepadUIManager = {
        EnableGamepadUI=function(name, nodes) gamepadEnabled=name end,
        DisableGamepadUI=function(name) gamepadDisabled=name end
      }
      WwiseAudioMgr = {PlaySound=function(self, name) playedSound=name end}
      function ProcAvgTextContent(text, language) return 'processed:' .. text end
      function GetAvgLuaRequireRoot(language) return 'preset/' end
      function require(path) return {SkipTips='normal skip hint', SkipBETips='bad ending skip hint'} end
      NovaAPI = {
        SetTMPText=function(node, value) node.text=value end,
        SetText_RubyTMP=function(node, value) node.text=value end,
        SetCanvasGroupAlpha=function(node, value) node.alpha=value end,
        SetSpriteRendererSprite=function(node, value) node.sprite=value end,
        SetTexture=function(node, value) node.texture=value end,
        GetAnimClipLength=function(anim, names) return 3.25 end
      }
      GameUIUtils = {GenerateRenderTextureFor2D=function(width,height)
        generatedTexture={width=width,height=height}; return generatedTexture
      end}
      function make_node() return {SetActive=function(self, value) self.active=value end} end
      function make_controller(panel_id)
        local c = {
          _panel={sAvgId='fixture', nCurLanguageIdx=2, _nPanelId=panel_id},
          nTimeHeadingDuration=1.4,
          mapIntroData={}, timers={}, resets=0,
          _mapNode={
            txtTime1={}, txtDay1={}, txtDay2={}, txtPos1={}, txtPos2={},
            goTimeHeading=make_node(), aniTime={Play=function(self,name) self.played=name end},
            txtStoryId={}, txtStoryTitle={}, rubyTmpContent={}, txtSkipTips={},
            cgWindow={}, goRootIntro=make_node(), acWindow={Play=function(self,name) self.played=name end},
            Camera={enabled=false}, sprBody={}, sprFace={}, rtRawImgChar={}, rtCharXYS={}, rawImgChar={},
            tmpRoleName={}, tmpRoleTitle={}, animChar={Play=function(self,name,layer,time)
              self.name=name; self.layer=layer; self.time=time
            end}
          }
        }
        function c._panel:GetAvgCharReuseRes(id) return 'resource:' .. id end
        function c:_ResetAllMenuBtn() self.resets=self.resets+1 end
        function c:AddTimer(...) self.timers[#self.timers+1]={...}; return self.timers[#self.timers] end
        function c:GetAvgPortrait(id,body,face)
          self.portraitRequest={id=id,body=body,face=face}
          return 'body-sprite','face-sprite',{x=11,y=22,z=0},{x=1.2,y=1.2,z=1},nil
        end
        return setmetatable(c, {__index=Avg_6_MenuCtrl})
      end
    ''')
    for name in ("SetSceneHeading", "_DelayHideHeading", "SetIntro", "_DOSetIntro",
                 "OnBtn_ConfirmIntro", "OnBtn_CloseIntro", "_delayProcIntro",
                 "OnEvent_AvgSkipCheckIntro", "NewCharIntro", "_delayHideNewChar"):
        lua.execute(method(source, f"function Avg_6_MenuCtrl:{name}("))
    lua.execute(method(editor, "function AvgEditorQuickPreview:QP_SetIntro("))

    cases = lua.execute('''
      local function eq(a,b,label) assert(a==b, label .. ': ' .. tostring(a) .. ' != ' .. tostring(b)) end
      local c=make_controller(1)
      eq(Avg_6_MenuCtrl.SetSceneHeading(c, {'18:30','October','7th','Sailstead','Beach'}), 1.4, 'heading scheduler return')
      eq(c._mapNode.txtTime1.text, '18:30', 'heading time')
      eq(c._mapNode.txtDay1.text, 'October', 'heading month')
      eq(c._mapNode.txtDay2.text, '7th', 'heading day')
      eq(c._mapNode.txtPos1.text, 'Sailstead', 'heading main location')
      eq(c._mapNode.txtPos2.text, 'Beach', 'heading sub-location')
      eq(c._mapNode.goTimeHeading.active, true, 'heading visible')
      eq(c._mapNode.aniTime.played, 'time_in', 'heading entrance animation')
      eq(c.timers[1][2], 1.9, 'heading hide timer offset')
      eq(c.bALL, false, 'heading blocks action bar')
      Avg_6_MenuCtrl._DelayHideHeading(c)
      eq(c._mapNode.goTimeHeading.active, false, 'heading hidden after timer')
      eq(c.bALL, true, 'heading restores action bar')

      c=make_controller(1)
      eq(Avg_6_MenuCtrl.SetIntro(c, {'icon','Episode 1','Encounter','synopsis',1}), 0, 'intro store returns immediately')
      eq(c.mapIntroData.fixture[5], 1, 'intro stores fifth field')
      Avg_6_MenuCtrl.SetIntro(c, {'replacement','ignored','ignored','ignored',0})
      eq(c.mapIntroData.fixture[1], 'icon', 'first intro wins')
      Avg_6_MenuCtrl.OnEvent_AvgSkipCheckIntro(c)
      eq(c._mapNode.txtStoryId.text, 'Episode 1', 'intro title display')
      eq(c._mapNode.txtStoryTitle.text, 'Encounter', 'intro name display')
      eq(c._mapNode.rubyTmpContent.text, 'processed:synopsis', 'intro content processing')
      eq(c._mapNode.txtSkipTips.text, 'processed:bad ending skip hint', 'bad ending skip hint selector')
      eq(c._mapNode.goRootIntro.active, true, 'intro modal visible')
      eq(c._mapNode.cgWindow.alpha, 0, 'intro starts with window alpha zero')
      eq(c.timers[1][2], 0.1, 'intro gamepad/window entrance delay')
      eq(events[1].id, 'tweenPause', 'intro pauses tweens')
      eq(events[2].id, 'blockInput', 'intro blocks input')
      eq(events[3].id, 'pauseEvent', 'intro pause event')
      Avg_6_MenuCtrl._delayProcIntro(c, nil, true)
      eq(gamepadEnabled, 'AVG_Intro', 'intro gamepad context')

      c=make_controller(1)
      Avg_6_MenuCtrl._DOSetIntro(c, {'icon','Episode 2','Name','plain',0})
      eq(c._mapNode.txtSkipTips.text, 'processed:normal skip hint', 'normal skip hint selector')
      c=make_controller(99)
      Avg_6_MenuCtrl.OnEvent_AvgSkipCheckIntro(c)
      eq(c._mapNode.goRootIntro.active, nil, 'editor bypasses player intro modal')
      c=make_controller(1)
      Avg_6_MenuCtrl.OnEvent_AvgSkipCheckIntro(c)
      eq(events[#events].id, 'avgSkip', 'missing intro forwards skip')

      c=make_controller(1)
      c._panel.sAvgId='new-character'
      eq(Avg_6_MenuCtrl.NewCharIntro(c, {'avg3_181','Narida','Captain','a','002',nil,nil,nil,1}), 3.05, 'new-character scheduler return')
      eq(c._panel.sAvgId, 'new-character', 'story id retained')
      eq(c.portraitRequest.id, 'resource:avg3_181', 'portrait reuse resolution')
      eq(c.portraitRequest.body, 'a', 'portrait body request')
      eq(c.portraitRequest.face, '002', 'portrait face request')
      eq(c._mapNode.sprBody.sprite, 'body-sprite', 'body sprite assignment')
      eq(c._mapNode.sprFace.sprite, 'face-sprite', 'face sprite assignment')
      eq(c._mapNode.rtRawImgChar.anchoredPosition3D.y, -518, 'portrait vertical centering')
      eq(c._mapNode.rtCharXYS.anchoredPosition.x, 0, 'default portrait x')
      eq(c._mapNode.rtCharXYS.anchoredPosition.y, 0, 'default portrait y')
      eq(c._mapNode.rtCharXYS.localScale.x, 1, 'default portrait scale')
      eq(c._mapNode.Camera.enabled, true, 'portrait camera enabled')
      eq(c._mapNode.rawImgChar.texture.width, 1024, 'render texture width')
      eq(c._mapNode.rawImgChar.texture.height, 1024, 'render texture height')
      eq(c._mapNode.tmpRoleName.text, 'Narida', 'role name')
      eq(c._mapNode.tmpRoleTitle.text, 'Captain', 'role title')
      eq(c._mapNode.animChar.name, 'animNewCharIntro_1', 'selected portrait animation')
      eq(c.timers[1][2], 3.25, 'portrait hide timer')
      eq(events[#events].id, 'blockInput', 'portrait blocks input for clip')
      eq(playedSound, 'ui_avg_charInfo', 'portrait presentation sound')
      Avg_6_MenuCtrl._delayHideNewChar(c)
      eq(c._mapNode.Camera.enabled, false, 'portrait camera disabled at end')
      eq(c.bALL, true, 'portrait restores action bar')

      local preview={nCurLanguageIdx=2,_mapNode={Avg_6_Menu=make_node(),txtStoryId={},txtStoryTitle={},rubyTmpContent={},txtSkipTips={}}}
      AvgEditorQuickPreview.QP_SetIntro(preview, {'icon','Preview title','Preview name','preview synopsis',1})
      eq(preview._mapNode.Avg_6_Menu.active, true, 'editor intro preview activates menu')
      eq(preview._mapNode.txtStoryId.text, 'Preview title', 'editor preview title')
      eq(preview._mapNode.txtStoryTitle.text, 'Preview name', 'editor preview name')
      eq(preview._mapNode.rubyTmpContent.text, 'processed:preview synopsis', 'editor preview content')
      eq(preview._mapNode.txtSkipTips.text, 'bad ending skip hint', 'editor preview hint')

      return {
        cases={
          'five-field scene heading, entrance animation, scheduler return, and delayed hide',
          'SetIntro first-write storage and no immediate player display',
          'skip-triggered intro modal, processed synopsis, tip selector, pause events, and gamepad context',
          'normal intro hint, editor bypass, and empty-intro skip forwarding',
          'NewCharIntro portrait assembly, offsets, nil defaults, render texture, animation, sound, and input block',
          'editor quick preview of SetIntro'
        },
        caveat='Lua source methods with mocked UI nodes, timers, events, text processing, animation lengths, audio, assets, and gamepad APIs'
      }
    ''')
    result = {"cases": [cases["cases"][i] for i in range(1, len(cases["cases"]) + 1)], "caveat": cases["caveat"]}
    result["source"] = {
        "commit": commit,
        "path": "Lua/Game/UI/Avg/Avg_6_MenuCtrl.lua",
        "sha256": hashlib.sha256(source_bytes).hexdigest(),
        "editor_preview_path": "Lua/Game/UI/Avg/AvgEditorQuickPreview.lua",
        "editor_preview_sha256": hashlib.sha256(editor_bytes).hexdigest(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
