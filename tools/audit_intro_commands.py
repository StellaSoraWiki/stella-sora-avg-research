#!/usr/bin/env python3
"""Audit intro and scene-heading fields across trusted pinned story Lua files."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

from lupa import LuaRuntime, lua_type


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"
COMMANDS = ("SetIntro", "SetSceneHeading", "NewCharIntro")


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def literal_indices(source, parameter_name):
    return sorted({int(value) for value in re.findall(
        rf"{re.escape(parameter_name)}\[(\d+)\]", source
    )})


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
        "options": avg / "AvgCmdParamOptionDefine.lua",
        "enum": avg / "AvgCmdEnum.lua",
        "menu_controller": avg / "Avg_6_MenuCtrl.lua",
        "editor": avg / "Editor/CmdInfo.lua",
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
    files = sorted(avg.glob("_*/Config/*.lua"))
    lua_load = lua.eval('''function(source, file)
      local chunk, err = load(source, file, "t", {})
      if chunk == nil then error(err) end
      return chunk()
    end''')

    handlers = {
        "SetIntro": method(source["menu_controller"], "function Avg_6_MenuCtrl:SetIntro("),
        "SetSceneHeading": method(source["menu_controller"], "function Avg_6_MenuCtrl:SetSceneHeading("),
        "NewCharIntro": method(source["menu_controller"], "function Avg_6_MenuCtrl:NewCharIntro("),
    }
    editor_roles = ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
    editor_methods = {
        name: {
            role: method(source["editor"], f"function CmdInfo.{role}_{name}(")
            for role in editor_roles
        }
        for name in COMMANDS
    }

    fields = {}
    for name in COMMANDS:
        definition = definitions[name]
        runtime_reads = literal_indices(handlers[name], "tbParam")
        if name == "SetIntro":
            # The dispatched method stores the table; the delayed presentation
            # method is the part that reads individual fields.
            runtime_reads = literal_indices(
                method(source["menu_controller"], "function Avg_6_MenuCtrl:_DOSetIntro("),
                "tbParam",
            )
        fields[name] = {
            "declared_parameter_count": len(definition["param"]),
            "runtime_reads": runtime_reads,
            "editor_visualizer_reads": literal_indices(editor_methods[name]["VisualizedCmd"], "param"),
            "editor_parser_writes": literal_indices(editor_methods[name]["ParseParam"], "tbParam"),
            "editor_serializer_reads": literal_indices(editor_methods[name]["TbDataToCfgStr"], "tbParam"),
        }

    usage = {
        name: {"rows": 0, "non_nil_parameter_rows": Counter(), "param5_values": Counter()}
        for name in COMMANDS
    }
    failures = []
    for path in files:
        relative = str(path.relative_to(avg))
        try:
            rows = lua_load(path.read_text(encoding="utf-8-sig"), relative)
            if lua_type(rows) != "table":
                raise ValueError("config did not return a table")
            for row_index in range(1, len(rows) + 1):
                row = rows[row_index]
                if lua_type(row) != "table" or row["cmd"] not in usage:
                    continue
                name = row["cmd"]
                params = row["param"]
                usage[name]["rows"] += 1
                if lua_type(params) == "table":
                    for index in range(1, 10):
                        if params[index] is not None:
                            usage[name]["non_nil_parameter_rows"][str(index)] += 1
                    if name == "SetIntro" and params[5] is not None:
                        value = params[5]
                        usage[name]["param5_values"][f"{type(value).__name__}:{value}"] += 1
        except Exception as error:
            failures.append({"file": relative, "error": str(error).split("\n", 1)[0]})

    result = {
        "source_commit": commit,
        "lua_version": lua.eval("_VERSION"),
        "config_glob": "_*/Config/*.lua",
        "config_file_count": len(files),
        "config_failures": failures,
        "source_sha256": {key: hashlib.sha256(value).hexdigest() for key, value in raw.items()},
        "field_contracts": fields,
        "option_values": {
            "NewCharAnim": [options["NewCharAnim"][i] for i in range(1, len(options["NewCharAnim"]) + 1)]
        },
        "story_usage": {
            name: {
                "rows": value["rows"],
                "non_nil_parameter_rows": dict(sorted(value["non_nil_parameter_rows"].items())),
                "set_intro_param5_values": dict(sorted(value["param5_values"].items())),
            }
            for name, value in usage.items()
        },
        "limits": [
            "Configs are executed as trusted Lua with an empty explicit global environment; this is not a security sandbox.",
            "Counts include locale variants and repeated stories, not unique stories.",
            "Non-nil field counts do not preserve explicit trailing nils or source spelling.",
            "Literal parameter reads are a source scan and do not resolve aliases or dynamic indices.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"files={len(files)} failures={len(failures)}")
    for name in COMMANDS:
        print(
            f"{name}: rows={usage[name]['rows']} declared={fields[name]['declared_parameter_count']} "
            f"runtime={fields[name]['runtime_reads']} editor-parse={fields[name]['editor_parser_writes']}"
        )


if __name__ == "__main__":
    main()
