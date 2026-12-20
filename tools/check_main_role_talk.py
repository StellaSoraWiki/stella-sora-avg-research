#!/usr/bin/env python3
"""Probe SetMainRoleTalk and its editor helpers from the pinned Lua source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from lupa import LuaRuntime


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"
COMMAND = "SetMainRoleTalk"


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def indices(source, expression):
    return sorted({int(value) for value in re.findall(expression, source)})


def lua_list(table):
    return [table[index] for index in range(1, len(table) + 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if commit != SOURCE_COMMIT:
        raise SystemExit(f"expected source commit {SOURCE_COMMIT}, got {commit}")

    avg = repo / "Lua/Game/UI/Avg"
    paths = {
        "definition": avg / "AvgCmdDefine.lua",
        "enum": avg / "AvgCmdEnum.lua",
        "options": avg / "AvgCmdParamOptionDefine.lua",
        "runtime": avg / "Avg_4_TalkCtrl.lua",
        "character_events": avg / "Avg_2_CharCtrl.lua",
        "editor": avg / "Editor/CmdInfo.lua",
    }
    raw = {name: path.read_bytes() for name, path in paths.items()}
    source = {name: data.decode("utf-8-sig") for name, data in raw.items()}

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end")
    lua.globals().ENUM = lua.execute(source["enum"])
    lua.globals().OPTIONS = lua.execute(source["options"])
    lua.execute('''
      function require(name)
        if name == "Game.UI.Avg.AvgCmdEnum" then return ENUM end
        if name == "Game.UI.Avg.AvgCmdParamOptionDefine" then return OPTIONS end
        error(name)
      end
    ''')
    definitions, _ = lua.execute(source["definition"])
    definition = definitions[COMMAND]
    declared_fields = len(definition["param"])

    runtime_method = method(source["runtime"], f"function Avg_4_TalkCtrl:{COMMAND}(")
    head_method = method(source["runtime"], "function Avg_4_TalkCtrl:_PlayHeadInOutAnim(")
    editor_methods = {
        role: method(source["editor"], f"function CmdInfo.{role}_{COMMAND}(")
        for role in ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
    }

    lua.execute('''
      Avg_4_TalkCtrl={}; CmdInfo={}
      EventId={
        AvgMainRoleTalk_Switch="switch",
        AvgMainRoleTalk_Set="set",
        AvgMainRoleTalk_Reset="reset",
        AvgMainRoleTalk_SetEmoji="emoji",
        AvgMainRoleTalk_Shake="shake"
      }
      events={}; maskFades={}; headTweens={}; headAlphaSets={}
      EventManager={Hit=function(id,...)
        events[#events+1]={id=id,args={...}}
      end}
      Ease={OutSine="OutSine",OutBack="OutBack",InSine="InSine",InBack="InBack"}
      Vector2=function(x,y) return {x=x,y=y} end
      NovaAPI={
        GetImageColor=function(image) return {a=image.a} end,
        SetCanvasGroupAlpha=function(image,target)
          image.a=target
          headAlphaSets[#headAlphaSets+1]=target
        end,
        ImageDoFade=function(image,target,duration,unscaled)
          local record={target=target,duration=duration,unscaled=unscaled}
          maskFades[#maskFades+1]=record
          return {SetDelay=function(_,delay) record.delay=delay end}
        end,
        GetDropDownValue=function() return 0 end
      }
      local function head_tween(kind,target,duration)
        local record={kind=kind,target=target,duration=duration}
        headTweens[#headTweens+1]=record
        return {
          SetUpdate=function(self,value) record.unscaled=value; return self end,
          SetEase=function(self,value) record.ease=value; return self end
        }
      end
      local function make_controller(maskAlpha)
        local c={nHeadInOutAnimDuration=0.5,nContentBgFadeDuration=0.35,resetCount=0}
        c._mapNode={
          imgThinkMask={a=maskAlpha},
          canvasGroup_Head={DOKill=function() end,
            DOFade=function(_,target,duration) return head_tween("fade",target,duration) end},
          rtHeadPos={anchoredPosition=nil,DOKill=function() end,
            DOAnchorPosY=function(_,target,duration) return head_tween("anchor_y",target,duration) end}
        }
        function c:ResetGamepadUI() self.resetCount=self.resetCount+1 end
        return setmetatable(c,{__index=Avg_4_TalkCtrl})
      end
      function run_case(param, maskAlpha)
        events={}; maskFades={}; headTweens={}; headAlphaSets={}
        local c=make_controller(maskAlpha)
        local result=Avg_4_TalkCtrl.SetMainRoleTalk(c,param)
        return {
          result=result,reset_count=c.resetCount,events=events,mask_fades=maskFades,
          head_tweens=headTweens,head_alpha_sets=headAlphaSets,
          final_mask_alpha=c._mapNode.imgThinkMask.a
        }
      end
    ''')
    for name in ("SetMainRoleTalk", "_PlayHeadInOutAnim"):
        lua.execute(method(source["runtime"], f"function Avg_4_TalkCtrl:{name}("))
    for text in editor_methods.values():
        lua.execute(text)

    probe = lua.execute('''
      local function check(ok,label) assert(ok,label) end
      local cases={}

      local c=run_case({0,0,"002","none","none","z",0,false,nil},0.5)
      check(c.result==0,"present/switch command returns zero")
      check(c.reset_count==1,"gamepad focus reset occurs")
      check(c.events[1].id=="switch" and c.events[1].args[1]=="avg3_100","nil character ID defaults to avg3_100")
      check(c.events[2].id=="emoji" and c.events[2].args[2]=="none" and c.events[2].args[3]==true,"emoji event requests sound-capable path")
      check(c.events[3].id=="shake" and c.events[3].args[2]=="none","shake event is still sent")
      check(c.mask_fades[1].target==0 and c.mask_fades[1].duration==0.25,"mask-off requests fixed 0.25 second fade")
      check(#c.head_tweens==0,"type zero does not run head entrance animation")
      cases[#cases+1]="type 0 switches portrait immediately, defaults actor ID, and fades mask off"

      c=run_case({1,1,"003","none","none","ca",0.6,true,"avg3_101"},0.5)
      check(c.result==0.6,"waited type 1 returns requested duration")
      check(#c.head_tweens==1 and c.head_tweens[1].kind=="fade" and c.head_tweens[1].target==1,"type 1 fades head in")
      check(c.head_tweens[1].duration==0.5 and c.head_tweens[1].ease=="OutSine" and c.head_tweens[1].unscaled==true,"head entrance has fixed source tween request")
      check(c.mask_fades[1]==nil,"already-visible mask does not request a fade")
      check(c.events[1].id=="set" and c.events[1].args[2]=="avg3_101" and c.events[1].args[3]=="ca" and c.events[1].args[4]=="003","type 1 sends actor, body and face")
      cases[#cases+1]="type 1 requests fixed fade-in and returns duration only when wait is enabled"

      c=run_case({2,0,"002","none","none","z",0.4,false,"avg3_100"},0)
      check(c.result==0,"nonwaiting type 2 returns zero")
      check(c.head_tweens[1].kind=="anchor_y" and c.head_tweens[1].target==-78 and c.head_tweens[1].ease=="OutBack","type 2 uses jump-in path")
      check(c.events[1].id=="set","type 2 uses set portrait event")
      cases[#cases+1]="type 2 requests jump-in and advances scheduler without waiting"

      c=run_case({3,0,"002","none","none","z",0.75,true,"avg3_100"},0.5)
      check(c.result==0.75,"waited type 3 returns requested duration")
      check(c.head_tweens[1].kind=="fade" and c.head_tweens[1].target==0,"type 3 fades head out")
      check(math.abs(c.mask_fades[1].delay-0.15)<0.000000001,"type 3 delays mask fade by 0.5 minus 0.35 seconds")
      check(c.events[1].id=="reset" and c.events[1].args[2]==0.5,"type 3 requests character reset over fixed duration")
      cases[#cases+1]="type 3 fades out, delays mask request, and asks the character controller to reset"

      c=run_case({4,1,"002","none","none","z",0.8,false,"avg3_100"},0.5)
      check(c.result==0,"nonwaiting type 4 returns zero")
      check(c.head_tweens[1].kind=="anchor_y" and c.head_tweens[1].target==-178 and c.head_tweens[1].ease=="InBack","type 4 uses jump-out path")
      check(c.events[1].id=="reset" and c.events[1].args[2]==0.5,"type 4 asks character controller to reset over fixed duration")
      cases[#cases+1]="type 4 requests jump-out while scheduler remains nonblocking"

      local ctrl={faceCleared=false}
      function ctrl:GetDDIndex(_,name) if name=="dd_AnimType" then return 3 else return 0 end end
      function ctrl:GetInputFace() return "004" end
      function ctrl:GetCharEmojiResName(index) return "emoji-slot-"..tostring(index) end
      function ctrl:GetDD(_,name) if name=="dd_ShakeType" then return "shake-slot" else return "body-slot" end end
      function ctrl:GetInputDuration() return 0.75 end
      function ctrl:GetTog() return true end
      function ctrl:GetAvgCharId() return "avg3_101" end
      function ctrl:SetInputFace(_,_,value) self.faceCleared=value==nil end
      local tr={Find=function() return {GetComponent=function() return {} end} end}
      local p={1,0,"002","none","none","z",0,false,"avg3_100"}
      CmdInfo.ParseParam_SetMainRoleTalk(ctrl,tr,p)
      check(p[1]==3 and p[2]==0 and p[3]==nil and ctrl.faceCleared,"editor type change clears face when entering exit animation")
      check(p[4]=="emoji-slot-1" and p[5]=="shake-slot" and p[6]=="body-slot","editor parser order is face, emoji, shake, body across positions 3-6")
      check(p[7]==0.75 and p[8]==true and p[9]=="avg3_101","editor parser reads duration, wait, and ninth actor field")
      cases[#cases+1]="editor parser maps nine fields and clears face on transition to exit type"

      local defaults=CmdInfo.VisualizedCmd_SetMainRoleTalk({}, {}, nil)
      check(#defaults==9 and defaults[7]==0 and defaults[8]==false and defaults[9]=="avg3_100","editor default has nine fields and differs from descriptor wait/duration defaults")
      local serialized=CmdInfo.TbDataToCfgStr_SetMainRoleTalk({},defaults)
      check(string.find(serialized,"avg3_100",1,true)~=nil,"serializer includes ninth actor field")
      cases[#cases+1]="editor nil default and serializer preserve the ninth actor field"

      return {cases=cases,defaults=defaults,serialized_default=serialized}
    ''')

    definition_labels = {
        "p3_editor_hint": definition["param"][3][4],
        "p4_editor_label": definition["param"][4][5],
        "p5_editor_hint": definition["param"][5][4],
        "p6_editor_hint": definition["param"][6][4],
        "p7_default": definition["param"][7][2],
        "p8_default": definition["param"][8][2],
    }
    runtime_indices = indices(runtime_method, r"tbParam\[(\d+)\]")
    parser_indices = indices(editor_methods["ParseParam"], r"tbParam\[(\d+)\]")
    serializer_indices = indices(editor_methods["TbDataToCfgStr"], r"tbParam\[(\d+)\]")
    visualizer_indices = indices(editor_methods["VisualizedCmd"], r"param\[(\d+)\]")
    result = {
        "schema": "set-main-role-talk-source-probe-v1",
        "source_commit": commit,
        "source_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
        "declaration_field_count": declared_fields,
        "declaration_hints": definition_labels,
        "runtime_parameter_indices": runtime_indices,
        "editor_parser_parameter_indices": parser_indices,
        "editor_serializer_parameter_indices": serializer_indices,
        "editor_visualizer_parameter_indices": visualizer_indices,
        "editor_default_values": lua_list(probe["defaults"]),
        "editor_serialized_default": probe["serialized_default"],
        "cases": lua_list(probe["cases"]),
        "limits": [
            "Original Talk controller and CmdInfo methods run with mocked event, UI, tween, and editor services.",
            "Avg_2_CharCtrl event receivers, sprite/prefab loading, animation assets, timers, rendered pixels, and the installed build are not executed.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"cases={len(result['cases'])} declaration_fields={declared_fields} runtime_indices={runtime_indices}")


if __name__ == "__main__":
    main()
