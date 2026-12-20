#!/usr/bin/env python3
"""Generate a complete source-to-research checklist from the reconciled command index."""
import argparse
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "research/commands/implementation-index.json"
MAP = ROOT / "research/commands/coverage-map.json"
DEFAULT_OUTPUT = ROOT / "research/commands/behavior-coverage.md"


def relative_link(path, label):
    return f"[{label}](../{path})"


def source_link(path, line, label):
    commit = "3992508e999f96ea1bde3585d6a1c232d03a3d15"
    return f"[{label}](https://github.com/MakoStar/ss-lua/blob/{commit}/{path}#L{line})"


def validate(index, coverage):
    if index["repo_commit"] != coverage["source_commit"]:
        raise ValueError("coverage map and implementation index use different source commits")

    source_names = {item["name"] for item in index["commands"]}
    mapped_names = []
    for group in coverage["groups"]:
        mapped_names.extend(group["commands"])
        for path in group["specifications"] + group["probes"]:
            if not (ROOT / "research" / path).is_file():
                raise ValueError(f"missing research reference: {path}")

    duplicates = sorted(name for name in set(mapped_names) if mapped_names.count(name) > 1)
    missing = sorted(source_names - set(mapped_names))
    extra = sorted(set(mapped_names) - source_names)
    if duplicates or missing or extra:
        raise ValueError(f"command mapping mismatch: duplicates={duplicates}, missing={missing}, extra={extra}")


def render(index, coverage):
    by_name = {item["name"]: item for item in index["commands"]}
    mapped = sum(bool(group["specifications"]) for group in coverage["groups"])
    commands_with_related_docs = sum(
        len(group["commands"]) for group in coverage["groups"] if group["specifications"]
    )
    commands_with_family_probes = sum(
        len(group["commands"]) for group in coverage["groups"] if group["probes"]
    )

    lines = [
        "# Command behavior coverage and remaining work",
        "",
        f"Generated from [`implementation-index.json`](implementation-index.json) at source commit `{index['repo_commit']}` and [`coverage-map.json`](coverage-map.json).",
        "",
        f"The map joins all {len(by_name)} catalogued command names. {commands_with_related_docs} names point to related subsystem research, and {commands_with_family_probes} have a family-level selected probe. Every row still needs a complete command contract covering parameters, defaults, validation, state changes, progression or input gates, asset needs, editor fields, and command-specific checks.",
        "",
        "Family-level links do not imply that every command in that family is fully documented or exercised by every listed probe. `Editor forms` reports extracted prefab matches and does not prove the controls work or match the pinned source version.",
        "",
        "## Family checklist",
        "",
    ]

    for group in coverage["groups"]:
        lines.extend([f"### {group['family']}", ""])
        if group["specifications"]:
            specs = ", ".join(relative_link(path, Path(path).stem) for path in group["specifications"])
            lines.extend([f"Related research: {specs}.", ""])
        else:
            lines.extend(["Related subsystem specification: not started.", ""])
        if group["probes"]:
            probes = ", ".join(relative_link(path, Path(path).stem) for path in group["probes"])
            lines.extend([f"Selected family probes: {probes}.", ""])
        else:
            lines.extend(["Selected family probes: none recorded.", ""])

        lines.extend([
            "| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |",
            "|---|---|---:|---:|---:|---|",
        ])
        for name in group["commands"]:
            item = by_name[name]
            handler = item["runtime_handler"]
            if handler:
                locator = source_link(handler["path"], handler["start_line"], handler["symbol"])
            else:
                bubble = item["separate_bubble_player_evidence"]
                if bubble:
                    locator = source_link(bubble[0]["path"], bubble[0]["start_line"], "separate bubble player")
                else:
                    locator = "unresolved"
            forms = item["editor_forms"]
            form_count = len(forms)
            lines.append(
                f"| `{name}` | {locator} | {item['corpus_occurrences']} | {item['fleeting_slice_occurrences']} | {form_count} | Open |"
            )
        lines.extend([""])

    lines.extend([
        "## Completion rule",
        "",
        "Change a command's contract state only after its source parameters and editor representation have been reconciled, its handler path and effects have been traced, blocking and asynchronous behavior have been established, relevant assets have been identified, and focused checks exercise those claims. Record source/build mismatches and unverified behavior beside the result. The current map does not mark any command complete.",
        "",
    ])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true", help="fail if the existing report differs")
    args = parser.parse_args()
    index = json.loads(INDEX.read_text())
    coverage = json.loads(MAP.read_text())
    validate(index, coverage)
    result = render(index, coverage)
    if args.check:
        if not args.output.exists() or args.output.read_text() != result:
            raise SystemExit(f"{args.output} is missing or stale")
    else:
        args.output.write_text(result)


if __name__ == "__main__":
    main()
