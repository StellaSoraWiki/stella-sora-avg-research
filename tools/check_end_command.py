#!/usr/bin/env python3
"""Probe the pinned End scheduler lifecycle, editor row, and curtain request."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime


PINNED_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def extract(source, start, end):
    a = source.index(start)
    return source[a:source.index(end, a)]


def lua_json(value):
    if hasattr(value, "items"):
        entries = list(value.items())
        if all(isinstance(key, int) for key, _ in entries):
            return [lua_json(value[i]) for i in range(1, len(value) + 1)]
        return {str(key): lua_json(item) for key, item in entries}
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    project_root = Path(__file__).resolve().parents[1]
    commit = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
    if commit != PINNED_COMMIT:
        raise SystemExit(f"expected pinned source commit {PINNED_COMMIT}, got {commit}")

    base = args.repo / "Lua/Game/UI/Avg"
    panel_path = base / "AvgPanel.lua"
    curtain_path = base / "Avg_9_CurtainCtrl.lua"
    define_path = base / "AvgCmdDefine.lua"
    editor_path = base / "Editor/CmdInfo.lua"
    fixture_path = base / "_en/Config/CG_disc4055.lua"
    panel = panel_path.read_text(encoding="utf-8")
    curtain = curtain_path.read_text(encoding="utf-8")
    definition_source = define_path.read_text(encoding="utf-8")
    editor = editor_path.read_text(encoding="utf-8")
    fixture_source = fixture_path.read_text(encoding="utf-8")

    definition = extract(definition_source, "  End = {", "\n}")
    assert "param" not in definition
    panel_run = extract(panel, "function AvgPanel:RUN(", "\nfunction AvgPanel:End(")
    panel_end = extract(panel, "function AvgPanel:End(", "\nfunction AvgPanel:onEnd(")
    panel_on_end = extract(panel, "function AvgPanel:onEnd(", "\nfunction AvgPanel:Jump(")
    curtain_end = extract(curtain, "function Avg_9_CurtainCtrl:SetEnd(", "\nfunction Avg_9_CurtainCtrl:OnEvent_SetCurtain(")
    editor_visual = extract(editor, "function CmdInfo.VisualizedCmd_End(", "\nfunction CmdInfo.TbDataToCfgStr_End(")
    editor_serialize = extract(editor, "function CmdInfo.TbDataToCfgStr_End(", "\nfunction CmdInfo.ParseParam_End(")
    editor_parse = extract(editor, "function CmdInfo.ParseParam_End(", "\nfunction CmdInfo.VisualizedCmd_BadEnding_Check(")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute(r'''
AvgPanel={}; Avg_9_CurtainCtrl={}; CmdInfo={}; calls={}
EventId={AvgSkipCheck="skip-check", AvgSkip="skip", AvgTryResume="try-resume",
         AvgSpeedUp="speed-up", AvgVoiceDuration="voice-duration", BlockInput="block-input"}
EventManager={}
function EventManager.Remove(id,...)
  -- Callback/self arguments contain Lua objects and functions. The End
  -- contract needs the event identifier, not an object graph dump.
  calls[#calls+1]={"remove",id}
end
function EventManager.Hit(id,...)
  local row={"hit",id}
  for i=1,select("#",...) do row[#row+1]=select(i,...) end
  calls[#calls+1]=row
end
NovaAPI={}
function NovaAPI.ImageDoFade(img,target,duration,flag)
  calls[#calls+1]={"curtain-fade",img,target,duration,flag}
end
function printLog(...) end
function printError(...) error(table.concat({...}," ")) end
'''+panel_run+panel_end+panel_on_end+curtain_end+editor_visual+editor_serialize+editor_parse+r'''
function new_panel(no_bg, row)
  calls={}
  AVG_EDITOR_PLAYING=true
  local img="curtain-img"
  local curtain=setmetatable({__cname="Avg_9_CurtainCtrl",
    gameObject={SetActive=function(_,value) calls[#calls+1]={"curtain-active",value} end},
    _mapNode={imgCurtain=img}}, {__index=Avg_9_CurtainCtrl})
  local p=setmetatable({AVG_NO_BG_MODE=no_bg,nCurIndex=1,sSpeedRate=1,
    tbAvgCfg={row or {cmd="End"}},_tbObjCtrl={curtain}}, {__index=AvgPanel})
  local EndMethod=AvgPanel.End
  p.mapProcFunc={End={ctrl=p,func=function(ctrl,param)
    local result=EndMethod(ctrl,param)
    calls[#calls+1]={"handler-return",result}
    return result
  end}}
  function p:AddTimer(count,interval,callback,...)
    local row={"timer",count,interval,callback}
    for i=1,select("#",...) do row[#row+1]=select(i,...) end
    calls[#calls+1]=row
  end
  function p:SetSystemBgm(value) calls[#calls+1]={"system-bgm",value} end
  function p:OnEvent_AvgSpeedUp(value) calls[#calls+1]={"speed-reset",value} end
  return p
end
''')

    fixture = lua.execute(fixture_source)
    fixture_row = fixture[len(fixture)]
    assert fixture_row["cmd"] == "End" and fixture_row["param"] is None
    background_panel = lua.eval("new_panel")(False, fixture_row)
    background_panel.RUN(background_panel)
    assert background_panel.nCurIndex is None
    background_calls = lua.eval("calls")
    background_data = lua_json(background_calls)
    assert any(call == ["handler-return", -1] for call in background_data)
    assert any(call[0] == "curtain-fade" and call[2] == 1 and call[3] == 1 for call in background_data)
    assert any(call == ["timer", 1, 1, "onEnd", True, True, True] for call in background_data)
    assert not any(call[0] == "hit" and call[1] == "StoryDialog_DialogEnd" for call in background_data)

    # The scheduled callback is represented by its source callback name. Invoke the
    # original end method explicitly to check the post-curtain notifications.
    lua.execute("calls={}")
    background_panel.onEnd(background_panel)
    callback_calls = lua_json(lua.eval("calls"))
    assert lua.globals().AVG_EDITOR_PLAYING is None
    assert any(call[0] == "system-bgm" and call[1] is False for call in callback_calls)
    assert any(call[0] == "speed-reset" and call[1] == 1 for call in callback_calls)
    assert any(call[0] == "hit" and call[1] == "block-input" and call[2] is False for call in callback_calls)
    assert any(call[0] == "hit" and call[1] == "StoryDialog_DialogEnd" for call in callback_calls)

    no_background_panel = lua.eval("new_panel")(True, fixture_row)
    no_background_panel.RUN(no_background_panel)
    no_background_calls = lua_json(lua.eval("calls"))
    assert lua.globals().AVG_EDITOR_PLAYING is None
    assert no_background_panel.nCurIndex is None
    assert any(call == ["handler-return", -1] for call in no_background_calls)
    assert not any(call[0] == "timer" for call in no_background_calls)
    assert any(call[0] == "hit" and call[1] == "StoryDialog_DialogEnd" for call in no_background_calls)
    editor_result = lua.execute(r'''local params={"sentinel"}
CmdInfo.ParseParam_End({},nil,params)
return {visual=CmdInfo.VisualizedCmd_End({},nil,nil),
  serialized=CmdInfo.TbDataToCfgStr_End({},nil), parser_value=params[1]}''')
    assert editor_result["visual"] is None
    assert editor_result["serialized"] == '  {cmd="End"},'
    assert editor_result["parser_value"] == "sentinel"

    forms = json.loads((project_root / "research/commands/editor-prefab-forms.json").read_text(encoding="utf-8"))["forms"]
    end_form = next(form for form in forms if form["grid"] == "command_config" and form["name"] == "End")
    assert end_form["has_parse_component"] is False and end_form["controls"] == []

    result = {
        "schema": "end-command-probe-v1",
        "source_commit": commit,
        "lua_version": lua.eval("_VERSION"),
        "source_sha256": {
            "AvgPanel.lua": hashlib.sha256(panel_path.read_bytes()).hexdigest(),
            "Avg_9_CurtainCtrl.lua": hashlib.sha256(curtain_path.read_bytes()).hexdigest(),
            "AvgCmdDefine.lua": hashlib.sha256(define_path.read_bytes()).hexdigest(),
            "CmdInfo.lua": hashlib.sha256(editor_path.read_bytes()).hexdigest(),
            "CG_disc4055.lua": hashlib.sha256(fixture_path.read_bytes()).hexdigest(),
        },
        "definition_has_params": "param" in definition,
        "editor_visualizer_returns_nil": editor_result["visual"] is None,
        "editor_serialized_row": editor_result["serialized"],
        "editor_parser_preserved_sentinel": editor_result["parser_value"] == "sentinel",
        "extracted_editor_form": {
            "path": end_form["path"],
            "has_parse_component": end_form["has_parse_component"],
            "control_count": len(end_form["controls"]),
        },
        "fleeting_fixture": {"row_ordinal": len(fixture), "command": fixture_row["cmd"], "param": fixture_row["param"]},
        "background_end_path": {"cursor_after_run": background_panel.nCurIndex, "calls_before_on_end": background_data},
        "post_curtain_end_path": callback_calls,
        "editor_playing_cleared_after_on_end": lua.globals().AVG_EDITOR_PLAYING is None,
        "no_background_end_path": {"cursor_after_run": no_background_panel.nCurIndex, "calls": no_background_calls},
        "limits": [
            "Original RUN, End, onEnd, curtain SetEnd, and editor methods execute under Lua 5.5 stubs.",
            "The one-second timer does not run; onEnd is explicitly invoked to inspect callback behavior.",
            "No curtain asset pixels, NovaAPI fade interpolation, real event subscribers, installed build, or game capture are established.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("end_cases=2 editor_fields=0 fixture_row=635 curtain_duration=1")


if __name__ == "__main__":
    main()
