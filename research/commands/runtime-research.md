# AVG command model: declarations, editor, runtime

## Scope and source pin

This report examines the Lua source checkout at `MakoStar/ss-lua`, commit `3992508e999f96ea1bde3585d6a1c232d03a3d15` (temporary local checkout `/tmp/ss-lua-research`). It does not establish equivalence with `/srv/StellaSora` installed assets. The existing `candidate-inventory.json` records SHA-256 digests for its scanned inputs and counts; use it as a reproducible index, not as a parsed/validated command catalog. Paths and line numbers below are relative to the pinned checkout.

## Executive model

A story is an ordered Lua table of `{cmd=..., param=...}` rows. The player resolves command names through an explicit `AvgPanel:BindCmdProcFunc` map, invokes the mapped controller with the positional `param` array, then advances, blocks, schedules a timer, or jumps based on the handler's return value and mutable player state. This is a data-driven interpreter with controller side effects, not a generic reflection call for every command. See `Lua/Game/UI/Avg/AvgPanel.lua:144-273,740-780`.

The editor is a separate layer over the same command rows. `AvgCmdDefine.lua` describes editor-facing allow/category/color/name/preview metadata and ordered typed parameter defaults; `Editor/CmdInfo.lua` has per-command visualizer, serializer, and parser methods. The editor dispatches these by naming convention (`VisualizedCmd_<cmd>`, `ParseParam_<cmd>`, `TbDataToCfgStr_<cmd>`) and uses command-name groups to select preview controllers. See `Lua/Game/UI/Avg/AvgCmdDefine.lua:8-...`, `Lua/Game/UI/Avg/Editor/CmdInfo.lua`, and `Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua:1216-1287,1340-1360,1540-1575`.

## Command universe and reconciliation

There is no single complete command list in one source. `research/commands/candidate-inventory.json` is the current machine-generated reconciliation index: it records declarations, editor method presence, candidate handler references, corpus counts, and demo counts. Its own header warns that it is regex-based and excludes dynamically built names. Treat its rows as leads requiring validation.

Observed source sets:

- **Definition schema:** `AvgCmdDefine.lua` is a keyed table. Each entry has fields such as `allow`, `category`, `color`, localized `name`, optional `preview`, and ordered `param` descriptors (type, default, widget/option source, label). For example, `SetBg` declares a stage command and six positional fields at lines 8-57. The module returns the definition table and aggregate widget counts at lines 3021 onward.
- **Editor implementation:** `CmdInfo.lua` provides three independently optional functions per command. A missing definition does not prove runtime absence, and an editor method without a definition may represent a legacy/special command. Editor lookup is dynamic by constructed method key; absent functions are tolerated in some refresh paths.
- **Runtime dispatch:** `AvgPanel.lua:144-273` explicitly binds executed commands to stage, character, L2D, transition, talk, phone, choice, menu, or panel methods. This map is the authoritative runtime allowlist for normal player execution in this source snapshot. It contains both controller methods and panel-local control-flow/audio functions.
- **Story corpus:** command names found in config files are usage evidence only. Story strings and Lua identifiers can create regex false positives. `CG_disc4055.lua` includes commands outside the basic definition set, while the runtime map determines whether a command is actually executable.
- **Prefab grid:** editor UI hierarchy is an additional presentation source, not proof of runtime implementation. Existing prefab hierarchy exports are structural evidence only.

The regex inventory reports 57 declaration entries, 72 distinct candidates across declarations/editor/story scanning, 14 story names without same-named definitions, and 279 occurrences of 20 names in the selected `CG_disc4055.lua` slice. These are scan outputs, not semantic totals. Keep the definition, editor, runtime, prefab, and story sets separate when building a portable catalog.

## Player interpreter and timing semantics

At `AvgPanel:RUN()` (`AvgPanel.lua:740-780`), the interpreter rejects a reentrant call while a command is marked executing, cancels a pending wait timer, returns if the current index is nil, applies a pending jump target, reads the current row, errors and stops on an unbound command, invokes the mapped function as `(controller, param)`, and increments the instruction index if it remains numeric. Return values have scheduler meaning: negative pauses without immediate progression; positive schedules a wait of that duration; zero recursively executes the next row immediately. The `Wait` handler stores a timer for positive durations and returns `-1`; when complete `_onWaitComplete` resumes `RUN()` (`AvgPanel.lua:824-834`).

Consequences for a portable interpreter: preserve row order and positional arrays (including nils); represent program counter, pending jump, wait state, active command, and controller state explicitly; define deterministic asynchronous completion events; avoid unbounded synchronous recursion in a new implementation while preserving zero-delay order. Do not assume every handler is a pure state update: controller methods launch animations, transitions, audio, or UI and may complete asynchronously.

Panel-local control flow includes `Jump`, `SetGroupId` (no-op at its direct handler), `Comment` (no-op), choice target handlers, and condition/bad-ending handlers. Jump/choice handlers communicate through mutable target/index state. The player also performs preprocessing: lines 664-688 scan configurations for special commands, and choice target data is built during setup; see `AvgPanel.lua:369-...` and `AvgPanel.lua:664-708`. A faithful import/runtime must model both preprocessing and execution, not only a linear loop.

## Editor contract

`AvgCmdDefine` is an editor schema, not the execution contract. Parameter descriptors are positional: stories store `param` as arrays and handlers consume those positions. Preserve order, nil entries, default values, and unknown extra values during Lua round-trip. Editor parsing and serialization must be loss-aware; the source has specialized `CmdInfo` routines, so generic string splitting is not justified.

Grid rendering reads `tbCmdData.cmd`, chooses the same-named child, and invokes `VisualizedCmd_<name>` if present (`AvgEditorCtrl.lua:1216-1239`). Value changes invoke `ParseParam_<name>` (`1277-1287`). Saving uses a `TbDataToCfgStr_<name>` lookup (`1340-1360`). Preview routes the command by membership in six groups and invokes the controller method by command name (`1540-1575`). These are three distinct pathways: editor visualization, text serialization, and live preview. Their support sets may differ.

## Demo slice: initial evidence

The existing inventory locates the selected story slice at source line 4449 and reports 279 command occurrences across 20 distinct names. At the first visible rows, the story sets a character line, waits 0.5 seconds, animates that character, then emits main-role and dialogue commands: `CG_disc4055.lua:4449-4517`. The ordered positional values in those rows are direct evidence that the script format includes explicit empty strings, booleans, and nil positions; do not normalize them away. The earlier project handoff identifies the intended demo boundary, but this report does not claim a completed end-to-end trace of prior-state dependencies or a rendered visual match.

## Portable architecture guidance (inference)

A platform-neutral player can separate: (1) Lua-compatible source AST/round-trip layer, (2) normalized command row preserving original name/params, (3) interpreter state machine and control-flow index, (4) domain controllers for scene/background, characters, transitions, dialogue, audio, phone, choices and menus, and (5) renderer/audio adapters. Keep unknown commands and unknown parameter tails intact for editing/export; at runtime expose an explicit unsupported-command error rather than silently dropping them. Model text/audio timing separately because `Wait` and handler return durations both affect progression.

These are design inferences from observed dispatch boundaries, not claims about equivalent rendering or timing on React/MobX, Roblox, or the installed game.

## Gaps to close before calling the catalog exhaustive

1. Parse `AvgCmdDefine.lua`, `CmdInfo.lua`, and all runtime controllers with a Lua parser; compare normalized names and parameter schemas.
2. Cross-check dynamic command dispatch, utility scripts, event-driven callbacks, and special preprocessing paths against the explicit `BindCmdProcFunc` table.
3. Extract all command-grid prefab children and reconcile them with editor metadata and actual command insertion options.
4. For every runtime command, capture handler source ranges, consumed parameter indexes, state mutations, return/wait behavior, asset dependencies, and missing-resource behavior.
5. Trace all rows from the selected demo start through disc end, including branch/choice reachability and state established before line 4449.
6. Hash and version installed bundles; independently confirm source-to-build equivalence and obtain reference captures for timing/visual comparison.

