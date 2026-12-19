# Story group selection: source-backed behavioral specification

Status: verified against the pinned Lua source for the cases below, **not** against the installed game build. This is a portable domain behavior, independent of rendering and editor presentation. Source: `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`, `Lua/Game/UI/Avg/AvgPanel.lua`, `RequireAndPreProcAvgConfig` around lines 309–323 and `ParseGroup` lines 549–575. Fixture: `Lua/Game/UI/Avg/_en/Config/DP_multi01.lua`; source hashes are in [test results](../tests/group-spec-results.json).

## Contract

1. After loading a config, the original caller invokes group selection **only if** the requested group ID has Lua type `string` and is not empty. Otherwise it retains the unfiltered configuration. Selection occurs before subsequent target preprocessing. The meaning and origin of `sHead` must be specified separately.
2. When selection runs, start with `match = false` and an empty output. Walk the source table in Lua `ipairs` order, which stops at the first missing positive integer index. Preserve input ordering.
3. For each `SetGroupId`, update `match`: it becomes true for head `DP` with requested group ID exactly `PLAY_ALL_PLAY_ALL`; otherwise it is the result of Lua equality between the marker's first parameter and the requested ID. The marker itself is not emitted. Missing or ill-typed marker parameters and malformed rows are not validated by this routine; record the original error behavior separately before specifying validation.
4. Each matching marker with head `PM` emits a new synthetic row `{cmd = "SetPhone", param = {0, 1, 1}}`, even when there are multiple matching markers. This row has no original source location.
5. Any non-marker row is emitted when `match` is true **or** its command is `End`. Thus every `End` encountered is emitted even outside a matched group, and matching can resume at a later duplicate marker. Selection is not equivalent to slicing between the first pair of markers. The selector does not itself execute rows; a later runtime `End` can terminate execution before subsequent selected rows.
6. The selected list is a derived execution view. The editable document retains all original rows, groups, syntax and unknown fields; generated rows must not be saved into the original story merely because the view was selected. Preservation and edit/export behavior still require independent specification and tests.

## Fixture and executable checks

`tools/check_group_spec.py` runs the original Lua function and a separately written version of this contract, comparing ordered source ordinals and synthetic rows. It uses trusted local source only; its empty Lua globals are not an instruction or resource sandbox. Seven cases pass: DP group 1, group 2, play-all, missing group, repeated markers with multiple `End` rows, PM insertion, and the DP-only play-all sentinel. Exact outputs and source SHA-256 hashes are in [group-spec-results.json](../tests/group-spec-results.json). Reproduce from workspace root with `/tmp/ss-unitypy/bin/python tools/check_group_spec.py --output research/tests/group-spec-results.json` (requires `lupa`).

For the real commission fixture, group `1` yields source rows 2–10 followed by source row 188 (`End`), one-based. Group `2` yields rows 12–19 and row 188. A missing group yields just row 188. These facts supersede any instruction to render by physically trimming the file at the next marker. They specify selection, not Live2D rendering, text layout, timing, loading failures or full player execution.

## Remaining challenges

Test the real caller's condition, loading and preprocessing together, inspect head derivation and group ID types, examine fixtures containing branches within groups, and establish whether the installed build matches this source. Fixture checks alone do not establish behavior on arbitrary malformed or executable Lua programs.
