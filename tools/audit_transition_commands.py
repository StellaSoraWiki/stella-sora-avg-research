#!/usr/bin/env python3
"""Audit transition and video command schemas across trusted pinned story Lua."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime, lua_type


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"
COMMANDS = ("SetFilm", "SetTrans", "SetWordTrans", "PlayVideo")


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def indices(source, parameter):
    import re

    return sorted({int(value) for value in re.findall(
        rf"{parameter}\[(\d+)\]", source
    )})


def keyed_counts(counter):
    return dict(sorted(counter.items()))


def valkey(value):
    return f"{type(value).__name__}:{value}"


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
        "controller": avg / "Avg_3_TransitionCtrl.lua",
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

    runtime_names = {
        "SetFilm": "SetFilm",
        "SetTrans": "SetTrans",
        "SetWordTrans": "SetWordTrans",
        "PlayVideo": "PlayVideo",
    }
    editor_roles = ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
    contracts = {}
    editor_functions = {}
    for name in COMMANDS:
        runtime_source = method(
            source["controller"], f"function Avg_3_TransitionCtrl:{runtime_names[name]}("
        )
        role_methods = {
            role: method(source["editor"], f"function CmdInfo.{role}_{name}(")
            for role in editor_roles
        }
        editor_functions[name] = role_methods
        declared = definitions[name]
        contracts[name] = {
            "declared_parameter_count": len(declared["param"]) if declared is not None else None,
            "runtime_parameter_indices": indices(runtime_source, "tbParam"),
            "editor_visualizer_parameter_indices": indices(role_methods["VisualizedCmd"], "param"),
            "editor_parser_parameter_indices": indices(role_methods["ParseParam"], "tbParam"),
            "editor_serializer_parameter_indices": indices(role_methods["TbDataToCfgStr"], "tbParam"),
        }

    # Execute each real VisualizedCmd nil/default branch to measure its actual tuple length.
    lua.execute("CmdInfo = {}")
    for role_methods in editor_functions.values():
        lua.execute(role_methods["VisualizedCmd"])
    lua.execute('''
      editorDefaults = {}
      local ctrl={tbBgEftName={[1]='effect-default'}, listEaseType={[0]='Linear'}}
      for _, name in ipairs({'SetFilm','SetTrans','SetWordTrans','PlayVideo'}) do
        local func=CmdInfo['VisualizedCmd_' .. name]
        local result=func(ctrl, {}, nil)
        editorDefaults[name]={count=#result, values={}}
        for i=1,#result do editorDefaults[name].values[i]=result[i] end
      end
    ''')
    defaults = lua.globals().editorDefaults
    for name in COMMANDS:
        default = defaults[name]
        contracts[name]["editor_visualizer_default_parameter_count"] = default["count"]
        contracts[name]["editor_visualizer_default_values"] = [
            default["values"][i] for i in range(1, default["count"] + 1)
        ]

    usage = {
        name: {"rows": 0, "non_nil_parameters": Counter(), "parameter_values": {}}
        for name in COMMANDS
    }
    value_indices = {"SetFilm": (1, 4), "SetTrans": (1, 2, 8), "SetWordTrans": (2, 3), "PlayVideo": (1, 7, 8)}
    for name, slots in value_indices.items():
        usage[name]["parameter_values"] = {str(i): Counter() for i in slots}
    failures = []
    for path in files:
        relative = str(path.relative_to(avg))
        try:
            rows = lua_load(path.read_text(encoding="utf-8-sig"), relative)
            if lua_type(rows) != "table":
                raise ValueError("config did not return a table")
            for index in range(1, len(rows) + 1):
                row = rows[index]
                if lua_type(row) != "table" or row["cmd"] not in usage:
                    continue
                name = row["cmd"]
                params = row["param"]
                usage[name]["rows"] += 1
                if lua_type(params) != "table":
                    continue
                for position in range(1, 10):
                    if params[position] is not None:
                        usage[name]["non_nil_parameters"][str(position)] += 1
                for position in value_indices[name]:
                    value = params[position]
                    if value is not None:
                        usage[name]["parameter_values"][str(position)][valkey(value)] += 1
        except Exception as error:
            failures.append({"file": relative, "error": str(error).split("\n", 1)[0]})

    result = {
        "source_commit": commit,
        "lua_version": lua.eval("_VERSION"),
        "config_glob": "_*/Config/*.lua",
        "config_file_count": len(files),
        "config_failures": failures,
        "source_sha256": {key: hashlib.sha256(value).hexdigest() for key, value in raw.items()},
        "field_contracts": contracts,
        "option_values": {
            name: [options[name][i] for i in range(1, len(options[name]) + 1)]
            for name in ("InOut", "Trans", "TransStyle", "Wait", "Eases")
        },
        "story_usage": {
            name: {
                "rows": value["rows"],
                "non_nil_parameter_rows": keyed_counts(value["non_nil_parameters"]),
                "selected_parameter_values": {
                    key: keyed_counts(counts) for key, counts in sorted(value["parameter_values"].items())
                },
            }
            for name, value in usage.items()
        },
        "limits": [
            "Configs are executed as trusted Lua with an empty explicit global environment; this is not a security sandbox.",
            "Counts include locale variants and repeated stories, not unique stories.",
            "Non-nil field counts do not preserve explicit trailing nils or source spelling.",
            "Parameter indices are literal source reads/writes; dynamic or forwarded field use may be missed.",
            "Editor default tuples are measured by executing the original VisualizedCmd nil branch, but do not prove widgets render or save successfully.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"files={len(files)} failures={len(failures)}")
    for name in COMMANDS:
        print(
            f"{name}: rows={usage[name]['rows']} declared={contracts[name]['declared_parameter_count']} "
            f"runtime={contracts[name]['runtime_parameter_indices']} "
            f"editor_default={contracts[name]['editor_visualizer_default_parameter_count']}"
        )


if __name__ == "__main__":
    main()
