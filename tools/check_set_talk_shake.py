#!/usr/bin/env python3
"""Probe SetTalkShake and its editor helpers from the pinned Lua source."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from lupa import LuaRuntime


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"
COMMAND = "SetTalkShake"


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
        "preset": avg / "AvgPreset.lua",
        "runtime": avg / "Avg_4_TalkCtrl.lua",
        "editor": avg / "Editor/CmdInfo.lua",
    }
    raw = {name: path.read_bytes() for name, path in paths.items()}
    source = {name: data.decode("utf-8-sig") for name, data in raw.items()}

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end")
    lua.globals().ENUM = lua.execute(source["enum"])
    lua.globals().OPTIONS = lua.execute(source["options"])
    lua.globals().PRESET = lua.execute(source["preset"])
    lua.execute('''
      function require(name)
        if name == "Game.UI.Avg.AvgCmdEnum" then return ENUM end
        if name == "Game.UI.Avg.AvgCmdParamOptionDefine" then return OPTIONS end
        error(name)
      end
    ''')
    definitions, _ = lua.execute(source["definition"])
    definition = definitions[COMMAND]

    runtime_method = method(source["runtime"], f"function Avg_4_TalkCtrl:{COMMAND}(")
    load_method = method(source["runtime"], "function Avg_4_TalkCtrl:_LoadPresetShake(")
    editor_methods = {
        role: method(source["editor"], f"function CmdInfo.{role}_{COMMAND}(")
        for role in ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
    }

    lua.execute('''
      Avg_4_TalkCtrl={}; CmdInfo={}; calls={}
      NovaAPI={
        DoShakeEffect=function(target,a,b,c)
          calls[#calls+1]={kind="do",target=target.label,payload={a,b,c}}
        end,
        StopShakeEffect=function(target)
          calls[#calls+1]={kind="stop",target=target.label}
        end
      }
      local targetNames={"Talk","SayThink","Dialog_1L","Dialog_1R","Dialog_2L","Dialog_2R"}
      function run_case(target,key,duration,wait)
        calls={}
        local nodes={}
        for i=1,#targetNames do
          local name=targetNames[i]
          local nodeName=({"shake_Talk","shake_SayThink","shake_Dialog_1L","shake_Dialog_1R","shake_Dialog_2L","shake_Dialog_2R"})[i]
          nodes[nodeName]={label=name}
        end
        local c={_mapNode=nodes,_panel={tbAvgPreset=PRESET}}
        setmetatable(c,{__index=Avg_4_TalkCtrl})
        local ret=Avg_4_TalkCtrl.SetTalkShake(c,{target,key,duration,wait})
        return {result=ret,calls=calls}
      end
    ''')
    lua.execute(load_method)
    lua.execute(runtime_method)
    for text in editor_methods.values():
        lua.execute(text)

    probe = lua.execute('''
      local function check(ok,label) assert(ok,label) end
      local cases={}
      local nodeNames={"Talk","SayThink","Dialog_1L","Dialog_1R","Dialog_2L","Dialog_2R"}
      local nodeKeys={"shake_Talk","shake_SayThink","shake_Dialog_1L","shake_Dialog_1R","shake_Dialog_2L","shake_Dialog_2R"}
      local presetData=PRESET.BgShakeType[4][2]
      for target=0,5 do
        local c=run_case(target,"Xiao",0,false)
        check(c.result==0,"nonwaiting shake returns zero")
        check(#c.calls==1 and c.calls[1].kind=="do","known table preset requests shake effect")
        check(c.calls[1].target==nodeNames[target+1],"target maps to correct dialogue surface")
        check(c.calls[1].payload[1]==presetData[1] and c.calls[1].payload[2]==presetData[2] and c.calls[1].payload[3]==presetData[3],"runtime forwards first three stored preset values")
      end
      cases[#cases+1]="all six target indices map to the matching surface and forward preset payload"

      local c=run_case(0,"none",0,false)
      check(#c.calls==0,"none skips shake API calls")
      cases[#cases+1]="none performs no effect call"

      c=run_case(0,"stop",0,false)
      check(#c.calls==1 and c.calls[1].kind=="stop" and c.calls[1].target=="Talk","numeric stop preset payload calls StopShakeEffect")
      local c2=run_case(1,"still",0,false)
      check(#c2.calls==1 and c2.calls[1].kind=="stop" and c2.calls[1].target=="SayThink","numeric still preset payload follows the same non-table stop branch")
      cases[#cases+1]="stop and still preset entries request StopShakeEffect"

      c=run_case(2,"not-a-preset",0,false)
      check(#c.calls==1 and c.calls[1].kind=="stop" and c.calls[1].target=="Dialog_1L","unknown non-none key requests stop")
      local c3=run_case(2,nil,0,false)
      check(#c3.calls==0,"nil shake key skips effect API calls")
      cases[#cases+1]="unknown non-none key stops while nil key does nothing"

      c=run_case(6,"Xiao",0.4,true)
      check(#c.calls==0 and c.result==0.4,"invalid target makes no effect call but still returns waited duration")
      cases[#cases+1]="invalid target does not change independent scheduler return"

      c=run_case(0,"Xiao",0.8,true)
      check(c.result==0.8,"positive waited duration is returned")
      c=run_case(0,"Xiao",0.8,false)
      check(c.result==0,"nonwaiting positive duration returns zero")
      c=run_case(0,"Xiao",0,true)
      check(c.result==0,"zero duration returns zero even when wait is true")
      cases[#cases+1]="duration and wait only determine scheduler return"

      local defaults=CmdInfo.VisualizedCmd_SetTalkShake({}, {}, nil)
      check(#defaults==4 and defaults[1]==0 and defaults[2]=="none" and defaults[3]==0 and defaults[4]==false,"editor nil default is four fields")
      local ctrl={}
      function ctrl:GetDDIndex(_,name) return name=="dd_Target" and 4 or 0 end
      function ctrl:GetDD(_,name) return name=="dd_ShakeType" and "Zhong" or "" end
      function ctrl:GetInputDuration() return 1.25 end
      function ctrl:GetTog() return true end
      local p={0,"none",0,false}
      CmdInfo.ParseParam_SetTalkShake(ctrl,{},p)
      check(p[1]==4 and p[2]=="Zhong" and p[3]==1.25 and p[4]==true,"editor parser writes four positional fields")
      local serialized=CmdInfo.TbDataToCfgStr_SetTalkShake({},defaults)
      check(string.find(serialized,"param={0,\\\"none\\\",0,false}",1,true)~=nil,"serializer emits all four fields")
      cases[#cases+1]="editor default, parser order and serializer cover the four fields"

      return {cases=cases,defaults=defaults,serialized_default=serialized}
    ''')

    option_targets = lua.globals().OPTIONS["TalkFrameType"]
    preset_rows = lua.globals().PRESET["BgShakeType"]
    preset_keys = [preset_rows[index][1] for index in range(1, len(preset_rows) + 1)]
    declared_defaults = [definition["param"][index][2] for index in range(1, len(definition["param"]) + 1)]
    result = {
        "schema": "set-talk-shake-source-probe-v1",
        "source_commit": commit,
        "source_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
        "declaration_field_count": len(definition["param"]),
        "declaration_defaults": declared_defaults,
        "talk_frame_type_options": lua_list(option_targets),
        "shake_preset_keys": preset_keys,
        "runtime_parameter_indices": indices(runtime_method, r"tbParam\[(\d+)\]"),
        "editor_parser_parameter_indices": indices(editor_methods["ParseParam"], r"tbParam\[(\d+)\]"),
        "editor_serializer_parameter_indices": indices(editor_methods["TbDataToCfgStr"], r"tbParam\[(\d+)\]"),
        "editor_visualizer_parameter_indices": indices(editor_methods["VisualizedCmd"], r"param\[(\d+)\]"),
        "editor_default_values": lua_list(probe["defaults"]),
        "editor_serialized_default": probe["serialized_default"],
        "cases": lua_list(probe["cases"]),
        "limits": [
            "Original SetTalkShake, preset loading, and CmdInfo methods run with mocked effect and editor services.",
            "NovaAPI shake interpolation, duration, units, animation timing, rendered pixels, and installed-build equivalence are not executed or established.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"cases={len(result['cases'])} preset_keys={len(preset_keys)} runtime_indices={result['runtime_parameter_indices']}")


if __name__ == "__main__":
    main()
