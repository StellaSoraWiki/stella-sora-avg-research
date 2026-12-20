#!/usr/bin/env python3
"""Audit SetCameraAperture's source/editor shape and uses in pinned story Lua."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime, lua_type


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"
COMMAND = "SetCameraAperture"


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def indices(source, parameter):
    import re

    return sorted({int(value) for value in re.findall(rf"{parameter}\[(\d+)\]", source)})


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

    avg = args.repo / "Lua/Game/UI/Avg"
    paths = {
        "definitions": avg / "AvgCmdDefine.lua",
        "enum": avg / "AvgCmdEnum.lua",
        "options": avg / "AvgCmdParamOptionDefine.lua",
        "runtime": avg / "Avg_4_TalkCtrl.lua",
        "editor": avg / "Editor/CmdInfo.lua",
        "editor_routes": avg / "Editor/AvgEditorCtrl.lua",
    }
    raw = {key: path.read_bytes() for key, path in paths.items()}
    source = {key: value.decode("utf-8-sig") for key, value in raw.items()}

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end")
    enum = lua.execute(source["enum"])
    options = lua.execute(source["options"])
    lua.globals().ENUM = enum
    lua.globals().OPTIONS = options
    lua.execute('''
      function require(name)
        if name == "Game.UI.Avg.AvgCmdEnum" then return ENUM end
        if name == "Game.UI.Avg.AvgCmdParamOptionDefine" then return OPTIONS end
        error(name)
      end
    ''')
    definitions, _ = lua.execute(source["definitions"])
    definition = definitions[COMMAND]

    runtime = method(source["runtime"], f"function Avg_4_TalkCtrl:{COMMAND}(")
    editor_roles = ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
    editor = {
        role: method(source["editor"], f"function CmdInfo.{role}_{COMMAND}(")
        for role in editor_roles
    }
    lua.execute("CmdInfo = {}")
    for text in editor.values():
        lua.execute(text)
    lua.execute("local ctrl={}; editorDefault=CmdInfo.VisualizedCmd_SetCameraAperture(ctrl, {}, nil)")
    default = lua.globals().editorDefault

    files = sorted(avg.glob("_*/Config/*.lua"))
    load_config = lua.eval('''function(text,file)
      local chunk,err=load(text,file,'t',{})
      if chunk==nil then error(err) end
      return chunk()
    end''')
    rows = 0
    values = Counter()
    missing_param = 0
    failures = []
    for path in files:
        relative = str(path.relative_to(avg))
        try:
            config = load_config(path.read_text(encoding="utf-8-sig"), relative)
            if lua_type(config) != "table":
                raise ValueError("config did not return a table")
            for index in range(1, len(config) + 1):
                row = config[index]
                if lua_type(row) != "table" or row["cmd"] != COMMAND:
                    continue
                rows += 1
                params = row["param"]
                if lua_type(params) != "table" or params[1] is None:
                    missing_param += 1
                    continue
                value = params[1]
                values[f"{type(value).__name__}:{value}"] += 1
        except Exception as error:
            failures.append({"file": relative, "error": str(error).split("\n", 1)[0]})

    route_source = source["editor_routes"]
    has_group_entry = COMMAND in route_source[
        route_source.index("self.tbGroupA ="):route_source.index("for i, v in ipairs(AllEnum.LanguageInfo)")
    ]
    has_qp_method = f"QP_{COMMAND}" in (avg / "AvgEditorQuickPreview.lua").read_text(encoding="utf-8-sig")
    result = {
        "source_commit": commit,
        "lua_version": lua.eval("_VERSION"),
        "config_glob": "_*/Config/*.lua",
        "config_file_count": len(files),
        "config_failures": failures,
        "source_sha256": {key: hashlib.sha256(value).hexdigest() for key, value in raw.items()},
        "command": COMMAND,
        "base_definition_present": definition is not None,
        "fields": {
            "runtime_parameter_indices": indices(runtime, "tbParam"),
            "editor_visualizer_parameter_indices": indices(editor["VisualizedCmd"], "param"),
            "editor_parser_parameter_indices": indices(editor["ParseParam"], "tbParam"),
            "editor_serializer_parameter_indices": indices(editor["TbDataToCfgStr"], "tbParam"),
            "editor_default_count": len(default),
            "editor_default_values": [default[index] for index in range(1, len(default) + 1)],
        },
        "editor_routes": {
            "command_preview_group_entry": has_group_entry,
            "named_quick_preview_method": has_qp_method,
        },
        "story_usage": {
            "rows": rows,
            "missing_parameter_1": missing_param,
            "parameter_1_values": dict(sorted(values.items())),
        },
        "limits": [
            "Configs are executed as trusted Lua with an empty explicit global environment; this is not a security sandbox.",
            "Counts include locale variants and repeated stories, not unique stories.",
            "The source definition table and editor preview routes are separate evidence; absence in one does not prove general unavailability.",
            "Prefab observations come from the installed local bundle and are not proof of source/build equivalence.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"files={len(files)} failures={len(failures)} rows={rows} p1={dict(sorted(values.items()))}")


if __name__ == "__main__":
    main()
