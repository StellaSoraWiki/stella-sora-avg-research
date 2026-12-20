#!/usr/bin/env python3
"""Probe Clear/ClearStage and their source editor paths with Lua 5.5 stubs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime


def extract(source, start, end):
    a = source.index(start)
    return source[a:source.index(end, a)]


def list_values(value):
    return [value[i] for i in range(1, len(value) + 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_commit = subprocess.check_output(
        ["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if source_commit != "3992508e999f96ea1bde3585d6a1c232d03a3d15":
        raise SystemExit(f"expected pinned source commit, got {source_commit}")
    base = args.repo / "Lua/Game/UI/Avg"
    panel_path = base / "AvgPanel.lua"
    define_path = base / "AvgCmdDefine.lua"
    editor_path = base / "Editor/CmdInfo.lua"
    fixture_path = base / "_en/Config/CG_disc4055.lua"
    char_path = base / "Avg_2_CharCtrl.lua"
    live2d_path = base / "Avg_2_L2DCtrl.lua"
    talk_path = base / "Avg_4_TalkCtrl.lua"
    stage_path = base / "Avg_0_Stage.lua"
    transition_path = base / "Avg_3_TransitionCtrl.lua"
    phone_path = base / "Avg_5_PhoneCtrl.lua"
    panel_source = panel_path.read_text(encoding="utf-8")
    define_source = define_path.read_text(encoding="utf-8")
    editor_source = editor_path.read_text(encoding="utf-8")
    fixture_source = fixture_path.read_text(encoding="utf-8")
    assert "  ClearStage = {" not in define_source

    definition = extract(define_source, "  Clear = {", "  SetGroupId = {")
    assert definition.index("P.ClrTalk") < definition.index("P.Wait")
    runtime_clear = extract(panel_source, "function AvgPanel:Clear(", "\nfunction AvgPanel:ClearStage(")
    runtime_clear_stage = extract(panel_source, "function AvgPanel:ClearStage(", "\nfunction AvgPanel:GetCharEmojiIndex(")
    editor_visual = extract(editor_source, "function CmdInfo.VisualizedCmd_Clear(", "\nfunction CmdInfo.TbDataToCfgStr_Clear(")
    editor_serialize = extract(editor_source, "function CmdInfo.TbDataToCfgStr_Clear(", "\nfunction CmdInfo.ParseParam_Clear(")
    editor_parse = extract(editor_source, "function CmdInfo.ParseParam_Clear(", "\nfunction CmdInfo.VisualizedCmd_ClearStage(")
    editor_clear_stage = extract(editor_source, "function CmdInfo.VisualizedCmd_ClearStage(", "\nfunction CmdInfo.VisualizedCmd_Comment(")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(r'''
AvgPanel={}; CmdInfo={}; calls={}
EventId={AvgClearAllChar="clear-characters", AvgClearTalk="clear-talk",
         AvgResetSpeed="reset-speed", AvgClearStage="clear-stage"}
EventManager={Hit=function(id,...)
  local row={id}
  for i=1,select("#",...) do row[#row+1]=select(i,...) end
  calls[#calls+1]=row
end}
WwiseAudioMgr={}
function WwiseAudioMgr:WwiseVoice_StopInAVG() calls[#calls+1]={"stop-voice"} end
function WwiseAudioMgr:PlaySound(key) calls[#calls+1]={"play-sound",key} end
function AvgPanel:SetBGM(param) calls[#calls+1]={"set-bgm",param} end
'''+runtime_clear+runtime_clear_stage+editor_visual+editor_serialize+editor_parse+editor_clear_stage+r'''
NovaAPI={}
function NovaAPI.SetToggleIsOn(toggle,value) toggle.value=value end
function NovaAPI.GetToggleIsOn(toggle) return toggle.value end
function NovaAPI.SetInputFieldText(input,value) input.value=value end
local function node(kind,value)
  local obj={value=value,active=nil}
  obj.gameObject={SetActive=function(_,active) obj.active=active end}
  function obj:GetComponent(_) return self end
  return obj
end
function new_clear_form(char,wait,talk,duration)
  local nodes={
    togClearAllChar=node("Toggle",char), togWait=node("Toggle",wait),
    togClearTalk=node("Toggle",talk), inputDuration=node("InputField",duration)
  }
  local tr={}
  function tr:Find(name) return nodes[name] end
  local ctrl={}
  function ctrl:GetInputDuration(_,_) return tonumber(nodes.inputDuration.value) end
  return ctrl,tr,nodes
end
function run_clear(param)
  calls={}
  local p=setmetatable({}, {__index=AvgPanel})
  local result=AvgPanel.Clear(p,param)
  return {result=result,calls=calls}
end
function run_clear_stage()
  calls={}
  local p=setmetatable({}, {__index=AvgPanel})
  local result=AvgPanel.ClearStage(p,{})
  return {result=result,calls=calls}
end
function run_editor()
  local defaults=CmdInfo.VisualizedCmd_Clear({},nil,nil)
  local ctrl,tr,nodes=new_clear_form(true,true,false,"0.25")
  local param={}
  CmdInfo.ParseParam_Clear(ctrl,tr,param)
  local visualCtrl,visualTr,visualNodes=new_clear_form(false,false,false,"0")
  CmdInfo.VisualizedCmd_Clear(visualCtrl,visualTr,{true,0.5,true,false})
  local blank=CmdInfo.VisualizedCmd_ClearStage({},nil,nil)
  local stageLine=CmdInfo.TbDataToCfgStr_ClearStage({},nil)
  return {
    defaults=defaults, parsed=param, parsed_duration_active=nodes.inputDuration.active,
    parsed_wait_active=nodes.togWait.active, visual_wait=visualNodes.togWait.value,
    visual_clear_talk=visualNodes.togClearTalk.value, clear_serialized=CmdInfo.TbDataToCfgStr_Clear({},param),
    clear_stage_visual=blank, clear_stage_serialized=stageLine
  }
end
''')

    results = lua.execute(r'''
local out={}
local r=run_clear({false,1,false,false})
assert(r.result==0 and #r.calls==0)
out.noop={return_value=r.result,calls=r.calls}
r=run_clear({true,0.4,true,false})
assert(r.result==0.4 and #r.calls==1 and r.calls[1][1]==EventId.AvgClearAllChar and r.calls[1][2]==0.4)
out.character_fade_wait={return_value=r.result,calls=r.calls}
r=run_clear({true,0,true,true})
assert(r.result==0 and #r.calls==2 and r.calls[1][1]==EventId.AvgClearAllChar and r.calls[2][1]==EventId.AvgClearTalk)
out.character_and_talk_zero_duration={return_value=r.result,calls=r.calls}
r=run_clear({false,0.4,true,true})
assert(r.result==0.4 and #r.calls==1 and r.calls[1][1]==EventId.AvgClearTalk)
out.talk_only_with_wait_flag={return_value=r.result,calls=r.calls}
local stage=run_clear_stage()
assert(stage.result==0 and #stage.calls==8)
assert(stage.calls[1][1]==EventId.AvgResetSpeed and stage.calls[2][1]==EventId.AvgClearStage and
       stage.calls[3][1]==EventId.AvgClearAllChar and stage.calls[4][1]==EventId.AvgClearTalk)
assert(stage.calls[5][1]=="stop-voice" and stage.calls[6][1]=="play-sound" and
       stage.calls[7][1]=="set-bgm" and stage.calls[8][1]=="set-bgm")
out.clear_stage={return_value=stage.result,calls=stage.calls,
                 bgm_requests={stage.calls[7][2],stage.calls[8][2]}}
return out
''')

    stage_bgm = results["clear_stage"]["bgm_requests"]
    assert len(stage_bgm) == 2
    editor_result = lua.eval("run_editor")()
    defaults = list_values(editor_result["defaults"])
    parsed = list_values(editor_result["parsed"])
    assert defaults == [True, 1, True, True]
    assert parsed == [True, 0.25, True, False]
    assert editor_result["visual_wait"] is True
    assert editor_result["visual_clear_talk"] is False
    assert editor_result["clear_stage_visual"] is None
    assert editor_result["clear_stage_serialized"] == '  {cmd="ClearStage"},'

    fixture = lua.execute(fixture_source)
    clear_rows = [
        (i, fixture[i]["param"])
        for i in range(1, len(fixture) + 1)
        if fixture[i] is not None and fixture[i]["cmd"] == "Clear"
    ]
    assert len(clear_rows) == 1
    fixture_ordinal, fixture_params = clear_rows[0]
    assert fixture_ordinal == 494
    fixture_result = lua.eval("run_clear")(fixture_params)
    assert fixture_result["result"] == 0
    assert len(fixture_result["calls"]) == 2

    def lua_calls(value):
        return lua_json(value)

    def lua_json(value):
        if hasattr(value, "items"):
            entries = list(value.items())
            if all(isinstance(key, int) for key, _ in entries):
                return [lua_json(value[i]) for i in range(1, len(value) + 1)]
            return {str(key): lua_json(item) for key, item in entries}
        return value

    result = {
        "schema": "clear-command-probe-v1",
        "lua_version": lua.eval("_VERSION"),
        "source_commit": source_commit,
        "source_sha256": {
            "AvgPanel.lua": hashlib.sha256(panel_path.read_bytes()).hexdigest(),
            "AvgCmdDefine.lua": hashlib.sha256(define_path.read_bytes()).hexdigest(),
            "CmdInfo.lua": hashlib.sha256(editor_path.read_bytes()).hexdigest(),
            "CG_disc4055.lua": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
            "Avg_2_CharCtrl.lua": hashlib.sha256(char_path.read_bytes()).hexdigest(),
            "Avg_2_L2DCtrl.lua": hashlib.sha256(live2d_path.read_bytes()).hexdigest(),
            "Avg_4_TalkCtrl.lua": hashlib.sha256(talk_path.read_bytes()).hexdigest(),
            "Avg_0_Stage.lua": hashlib.sha256(stage_path.read_bytes()).hexdigest(),
            "Avg_3_TransitionCtrl.lua": hashlib.sha256(transition_path.read_bytes()).hexdigest(),
            "Avg_5_PhoneCtrl.lua": hashlib.sha256(phone_path.read_bytes()).hexdigest(),
        },
        "definition_boolean_order": ["clear talk", "wait"],
        "editor_and_runtime_boolean_order": ["wait", "clear talk"],
        "editor": {
            "nil_visualizer_default": defaults,
            "parse_params": parsed,
            "duration_control_active": editor_result["parsed_duration_active"],
            "wait_control_active": editor_result["parsed_wait_active"],
            "visualized_wait": editor_result["visual_wait"],
            "visualized_clear_talk": editor_result["visual_clear_talk"],
            "clear_serialized": editor_result["clear_serialized"],
            "clear_stage_visualizer_returns_nil": editor_result["clear_stage_visual"] is None,
            "clear_stage_serialized": editor_result["clear_stage_serialized"],
        },
        "clear_cases": {
            key: {"return_value": results[key]["return_value"], "calls": lua_calls(results[key]["calls"])}
            for key in ("noop", "character_fade_wait", "character_and_talk_zero_duration", "talk_only_with_wait_flag")
        },
        "clear_stage": {
            "return_value": results["clear_stage"]["return_value"],
            "calls": lua_calls(results["clear_stage"]["calls"]),
            "bgm_requests": lua_json(stage_bgm),
        },
        "fleeting_fixture": {
            "row_ordinal": fixture_ordinal,
            "params": list_values(fixture_params),
            "return_value": fixture_result["result"],
            "calls": lua_calls(fixture_result["calls"]),
        },
        "limits": [
            "Original AvgPanel and CmdInfo methods execute with Lua 5.5 stubs.",
            "No Unity event listeners, character fade, talk canvas animation, audio, installed build, or game frames are executed.",
            "The base declaration and editor/runtime boolean-order mismatch is checked from the pinned source text and reported explicitly.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("clear_cases=4 clear_stage_calls=8 editor_fields=4 fixture_row=494")


if __name__ == "__main__":
    main()
