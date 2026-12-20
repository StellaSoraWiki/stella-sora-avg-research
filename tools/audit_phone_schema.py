#!/usr/bin/env python3
"""Audit phone command fields and usage across trusted Lua story configs."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess

from lupa import LuaRuntime, lua_type


COMMANDS = ("SetPhone", "SetPhoneMsg", "SetPhoneThinking")
SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def source_method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def index_reads(source):
    return sorted({int(value) for value in re.findall(r"tbParam\[(\d+)\]", source)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_commit = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
    if source_commit != SOURCE_COMMIT:
        raise SystemExit(f"expected source commit {SOURCE_COMMIT}, got {source_commit}")
    avg = args.repo / "Lua/Game/UI/Avg"
    paths = {
        "definitions": avg / "AvgCmdDefine.lua",
        "options": avg / "AvgCmdParamOptionDefine.lua",
        "enum": avg / "AvgCmdEnum.lua",
        "panel": avg / "Avg_5_PhoneCtrl.lua",
        "editor": avg / "Editor/CmdInfo.lua",
    }
    raw = {key: path.read_bytes() for key, path in paths.items()}
    text = {key: value.decode("utf-8-sig") for key, value in raw.items()}

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end")
    enum = lua.execute(text["enum"])
    options = lua.execute(text["options"])
    lua.globals().ENUM = enum
    lua.globals().OPTIONS = options
    lua.execute('''
      function require(name)
        if name == "Game.UI.Avg.AvgCmdEnum" then return ENUM end
        if name == "Game.UI.Avg.AvgCmdParamOptionDefine" then return OPTIONS end
        error(name)
      end
    ''')
    definitions, _ = lua.execute(text["definitions"])
    definition_summary = {}
    for name in COMMANDS:
        definition = definitions[name]
        definition_summary[name] = {
            "declared_parameter_count": len(definition["param"]),
            "allowed_story_heads": [definition["allow"][i] for i in range(1, len(definition["allow"]) + 1)],
        }
    definition_summary["SetPhone"]["PhoneAnim_option_count"] = len(options["PhoneAnim"])
    definition_summary["SetPhoneMsg"]["MsgType_option_count"] = len(options["MsgType"])

    handlers = {
        name: source_method(text["panel"], f"function Avg_5_PhoneCtrl:{name}(")
        for name in COMMANDS
    }
    editor_methods = {
        name: {
            role: source_method(text["editor"], f"function CmdInfo.{role}_{name}(")
            for role in ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
        }
        for name in COMMANDS
    }
    method_fields = {}
    for name in COMMANDS:
        method_fields[name] = {
            "runtime_parameter_indices": index_reads(handlers[name]),
            "editor_parse_parameter_indices": index_reads(editor_methods[name]["ParseParam"]),
            "editor_serializer_parameter_indices": index_reads(editor_methods[name]["TbDataToCfgStr"]),
        }

    lua_load = lua.eval('''function(source, file)
      local chunk, err = load(source, file, "t", {})
      if chunk == nil then error(err) end
      return chunk()
    end''')
    files = sorted(avg.glob("_*/Config/*.lua"))
    usage = {name: {"rows": 0, "param1_values": Counter(), "non_nil_indices": Counter()} for name in COMMANDS}
    failures = []
    for path in files:
        relative_path = str(path.relative_to(avg))
        try:
            rows = lua_load(path.read_text(encoding="utf-8-sig"), relative_path)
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
                    first = params[1]
                    usage[name]["param1_values"][f"{type(first).__name__}:{first}"] += 1
                    for index in range(1, 10):
                        if params[index] is not None:
                            usage[name]["non_nil_indices"][str(index)] += 1
        except Exception as error:
            failures.append({"file": relative_path, "error": str(error).split("\n", 1)[0]})

    result = {
        "source_commit": source_commit,
        "lua_version": lua.eval("_VERSION"),
        "config_glob": "_*/Config/*.lua",
        "config_file_count": len(files),
        "config_failures": failures,
        "source_sha256": {key: hashlib.sha256(data).hexdigest() for key, data in raw.items()},
        "definition_summary": definition_summary,
        "method_fields": method_fields,
        "story_usage": {
            name: {
                "rows": values["rows"],
                "param1_values": dict(sorted(values["param1_values"].items())),
                "non_nil_parameter_rows": dict(sorted(values["non_nil_indices"].items())),
            }
            for name, values in usage.items()
        },
        "limits": [
            "Story files are executed as trusted Lua in Lupa with an empty explicit global environment. This is not a security sandbox.",
            "Counts include locale variants and repeated stories. They are not unique story counts.",
            "Non-nil parameter counts do not preserve explicit trailing nils or source spelling.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"files={len(files)} failures={len(failures)}")
    for name in COMMANDS:
        print(f"{name}: {usage[name]['rows']} rows; runtime fields={method_fields[name]['runtime_parameter_indices']}; editor serializer fields={method_fields[name]['editor_serializer_parameter_indices']}")


if __name__ == "__main__":
    main()
