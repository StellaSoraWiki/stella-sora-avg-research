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


COMMANDS = (
    "SetPhone",
    "SetPhoneMsg",
    "SetPhoneThinking",
    "SetPhoneMsgChoiceBegin",
    "SetPhoneMsgChoiceJumpTo",
    "SetPhoneMsgChoiceEnd",
)
SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def source_method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def index_reads(source, parameter_name="tbParam"):
    """Return literal indices plus indices implied by simple numeric for-loops."""
    indices = {
        int(value)
        for value in re.findall(rf"{re.escape(parameter_name)}\[(\d+)\]", source)
    }
    loops = re.findall(r"for\s+(\w+)\s*=\s*(\d+)\s*,\s*(\d+)\s+do", source)
    for variable, start, end in loops:
        expressions = re.findall(
            rf"{re.escape(parameter_name)}\[\s*{variable}\s*(?:\+\s*(\w+|\d+))?\s*\]",
            source,
        )
        for offset_name in expressions:
            if offset_name == "":
                offsets = (0,)
            elif offset_name.isdigit():
                offsets = (int(offset_name),)
            else:
                offset_match = re.search(
                    rf"local\s+{re.escape(offset_name)}\s*=([^\n]+)", source
                )
                if offset_match is None:
                    continue
                offsets = tuple(int(value) for value in re.findall(r"\b\d+\b", offset_match.group(1)))
            for offset in offsets:
                indices.update(range(int(start) + offset, int(end) + offset + 1))
    return sorted(indices)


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
        "all_enum": args.repo / "Lua/GameCore/Common/AllEnum.lua",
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
    lua_load = lua.eval('''function(source, file)
      local chunk, err = load(source, file, "t", {})
      if chunk == nil then error(err) end
      return chunk()
    end''')
    phone_msg_enum = re.search(
        r"AllEnum\.PhoneMsgType\s*=\s*\{(.*?)\n\}", text["all_enum"], re.DOTALL
    )
    if phone_msg_enum is None:
        raise ValueError("could not locate AllEnum.PhoneMsgType")
    phone_msg_type = lua.execute("return {" + phone_msg_enum.group(1) + "\n}")
    definition_summary = {}
    for name in COMMANDS:
        definition = definitions[name]
        definition_summary[name] = {
            "declared_parameter_count": len(definition["param"]),
            "allowed_story_heads": [definition["allow"][i] for i in range(1, len(definition["allow"]) + 1)],
        }
    definition_summary["SetPhone"]["PhoneAnim_option_count"] = len(options["PhoneAnim"])
    definition_summary["SetPhoneMsg"]["MsgType_option_count"] = len(options["MsgType"])
    definition_summary["PhoneMsgType_enum_names"] = sorted(key for key, _ in phone_msg_type.items())
    definition_summary["PhoneMsgType_ReplyEmoji_value"] = phone_msg_type["ReplyEmoji"]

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
            "editor_visualized_parameter_indices": index_reads(
                editor_methods[name]["VisualizedCmd"], "param"
            ),
            "editor_parse_parameter_indices": index_reads(editor_methods[name]["ParseParam"]),
            "editor_serializer_parameter_indices": index_reads(editor_methods[name]["TbDataToCfgStr"]),
        }

    files = sorted(avg.glob("_*/Config/*.lua"))
    usage = {name: {"rows": 0, "param1_values": Counter(), "non_nil_indices": Counter()} for name in COMMANDS}
    choice_shapes = {
        "female": {
            "first_choice_kind": Counter(),
            "choice_item_kinds": Counter(),
            "choice_count": Counter(),
        },
        "male": {
            "first_choice_kind": Counter(),
            "choice_item_kinds": Counter(),
            "choice_count": Counter(),
        },
    }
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
                    if name == "SetPhoneMsgChoiceBegin":
                        for gender, offset in (("female", 0), ("male", 3)):
                            choices = []
                            for index in range(2, 5):
                                value = params[index + offset]
                                if value is None or value == "":
                                    value = params[index]
                                if value is not None and value != "":
                                    choices.append(str(value))
                            for choice in choices:
                                if choice.startswith("emoji_"):
                                    item_kind = "emoji_prefix"
                                elif choice.startswith("pic_"):
                                    item_kind = "picture_prefix"
                                else:
                                    item_kind = "text_or_other"
                                choice_shapes[gender]["choice_item_kinds"][item_kind] += 1
                            first = choices[0] if choices else ""
                            if first.startswith("emoji_"):
                                kind = "emoji_prefix"
                            elif first.startswith("pic_"):
                                kind = "picture_prefix"
                            elif first:
                                kind = "text_or_other"
                            else:
                                kind = "no_choice"
                            choice_shapes[gender]["first_choice_kind"][kind] += 1
                            choice_shapes[gender]["choice_count"][str(len(choices))] += 1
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
        "choice_begin_shapes": {
            gender: {
                key: dict(sorted(counts.items()))
                for key, counts in values.items()
            }
            for gender, values in choice_shapes.items()
        },
        "limits": [
            "Story files are executed as trusted Lua in Lupa with an empty explicit global environment. This is not a security sandbox.",
            "Counts include locale variants and repeated stories. They are not unique story counts.",
            "Non-nil parameter counts do not preserve explicit trailing nils or source spelling.",
            "Dynamic parameter indices are inferred from simple numeric loops and constant offsets, not from a general Lua data-flow analysis.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"files={len(files)} failures={len(failures)}")
    for name in COMMANDS:
        print(f"{name}: {usage[name]['rows']} rows; runtime fields={method_fields[name]['runtime_parameter_indices']}; editor serializer fields={method_fields[name]['editor_serializer_parameter_indices']}")


if __name__ == "__main__":
    main()
