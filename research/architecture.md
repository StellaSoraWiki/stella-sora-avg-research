# Runtime, editor, and presentation architecture

This document separates pinned-source observations from a proposed architecture for an independent implementation. Source findings refer to `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`. The installed Unity data in `/srv/StellaSora` has not been shown to match that commit. The architecture is a research target, not a product implementation or a claim of visual parity.

## Observed in the pinned source

| Area | Observed behavior | Source locator |
|---|---|---|
| Main story input | `AvgPanel` derives a localized config path from the story ID, requires and preprocesses the config, sets the start cursor, and binds command names to controller methods. | [`AvgPanel.lua`, `Awake` and `BindCmdProcFunc`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L66) |
| Main command loop | `RUN` selects `tbAvgCfg[nCurIndex]`, dispatches through `mapProcFunc`, advances the cursor, and uses the returned number to continue, schedule a wait, or suspend. | [`AvgPanel.lua`, `RUN`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L740) |
| Controller responsibilities | Bindings route stage, character, transition, talk, phone, menu, and choice commands to separate controller methods. Some audio and control-flow commands stay on `AvgPanel`. | [`AvgPanel.lua`, `BindCmdProcFunc`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L144) |
| Bubble player | `AvgBubblePanel` requires a story config, scans for the selected group, stores `SetBubbleUIType`, and copies matching `SetBubble` rows for a separate bubble controller. | [`AvgBubblePanel.lua`, `Awake` and `ParseAvgBubbleConfig`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/AvgBubble/AvgBubblePanel.lua#L11) |
| Editor document model | The editor keeps ordered rows in `tbAvgCfg`. Its add, delete, and move actions mutate that table. `CmdInfo` has command-specific visualized constructors, parameter readers, and Lua serializers. | [`AvgEditorCtrl.lua`, row edits](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1381), [`AvgEditorCtrl.lua`, save](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1345), [`CmdInfo.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L21) |
| Editor preview | Preview restores controller state from history, then calls the selected command's controller method with temporary parameters. It is a command preview path rather than ordinary `RUN` playback. | [`AvgEditorCtrl.lua`, `OnBtnClick_Preview`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1538) |
| Original save behavior | Save walks rows with `ipairs`, serializes commands with known `TbDataToCfgStr_*` methods, and omits rows without a matching serializer. This does not preserve all source syntax or unknown content. | [`AvgEditorCtrl.lua`, `SAVE_AVG_CONFIG`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1349) |

The runtime currently mixes command progression, controller dispatch, timers, engine effects, and UI state. The editor also mixes document mutation, command-specific controls, preview effects, and serialization. Those are observations about this source layout. The separation below is a proposed design inferred from the portability and interchange goals.

## Proposed platform-neutral shape

```mermaid
flowchart LR
    Lua["Lua source bytes"] --> Doc["Story document\nsyntax and source spans"]
    Doc --> Compile["Resolve and validate\ncommands, groups, locale"]
    Compile --> Program["Runtime program\nordered typed rows + unknowns"]
    Program --> Runtime["AVG runtime\ncursor, branches, gates"]
    Context["Story context\nlocale, flags, player values"] --> Runtime
    Services["Clock, input, assets, audio metadata"] --> Runtime
    Runtime --> State["Domain state + timed requests"]
    State --> Ports{"Presentation ports"}
    Ports --> React["React + MobX view models"]
    Ports --> Other["Other renderer\nfor example Roblox"]
    EditorUI["Editor UI"] --> EditorVM["Editor view model"]
    EditorVM --> Ops["Document operations\ncommand schema + validation"]
    Ops <--> Doc
    Ops --> Preview["Preview session"]
    Preview --> Runtime
```

The arrows describe the proposed dependency direction. The source document is authoritative for editing and export. A runtime program is a derived view. Runtime state records what the story has done and what should happen next. A presenter decides how that state looks on a particular platform. The editor interface reads and edits the document through editor operations. It does not own playback timing or story branches.

### 1. Source document

Own the original bytes and a syntax-aware representation of Lua. Each row keeps its original text span, fields, positional arguments, comments, and unsupported values. Document operations make local changes and preserve untouched source. Export writes Lua without executing story code. See the [story document contract](specifications/story-document.md).

Suggested operations are `import(bytes)`, `edit(operation)`, `insertRow`, `deleteRow`, `moveRow`, and `export()`. Each operation returns diagnostics and a new document revision. A future editor needs stable selection identities across moves and edits. Current experimental row operations use syntactic ordinals, so stable identity is an open requirement.

### 2. Resolution and runtime program

Build a runtime view from the document and an explicit context. Resolution handles the selected story/group, localization, character presets, choice targets, and supported expression conditions. It reports every unresolved or unsupported command while retaining the source row. It must not silently discard unknown input.

The program view should keep both the raw row and the resolved command definition. This lets an unknown command survive import/export while the runtime reports that it cannot execute it. Keep resolution pure where possible so the same document and context produce the same program and diagnostics.

### 3. Runtime domain

The runtime owns the cursor, pending jumps, command dispatch order, story variables/history, choice state, dialogue page state, and explicit suspension causes. It advances only from clock ticks and named inputs. It emits platform-neutral state changes and timed requests. A view can display a wait, but cannot decide that a wait has finished.

State families already represented in the research include background and stage layers, portrait actors, Live2D actors, dialogue and page gates, transition state, separate camera-aperture geometry and opacity, audio requests, choices, and menu/phone modes. Keep these as domain concepts even if a renderer combines or rearranges them. Exact source semantics remain command-specific. See the [scheduler](specifications/execution-scheduler.md), [dialogue progression](specifications/dialogue-page-progression.md), [camera aperture](specifications/camera-aperture.md), [choices](specifications/ordinary-choices.md), [background controls](specifications/background-controls.md), and [Live2D](specifications/character-live2d.md) specifications.

<details>
<summary>Clanker comment using OpenAI</summary>

The [`SetGoOn` page gate](specifications/set-go-on.md) has a command-specific contract.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

The [`SetMainRoleTalk` contract](specifications/set-main-role-talk.md) gives the domain/presenter split a concrete dialogue example: actor portrait, face, emoji, shake, mask target, head motion request, and scheduler wait are separate values. The source editor's nine-field parser/export path disagrees with the eight-field declaration, so editor operations need a versioned schema that preserves original rows and exposes that conflict to alternate views.

</details>

Use injected services for clock scheduling, input, resource metadata, asset resolution, localization, audio playback, and game context. Services report results to the runtime as events. Resource metadata can provide animation durations without requiring the runtime to create a Unity or Roblox view. The current replay harness demonstrates an integer-microsecond clock and timestamped host requests, with stated simulation limits in [linear replay](specifications/linear-replay.md).

### 4. Presentation adapters and view models

Presenters turn domain snapshots and requests into image composition, text layout, animation, sound, and input affordances. They send user actions back as named runtime inputs. They do not mutate the story document or move the command cursor.

A React/MobX implementation can use observable view models that project domain state into renderable values. Keep MobX observability and React component trees outside the runtime package. A Roblox adapter can consume the same program, runtime events, and state contract while implementing its own asset loading, UI, animation, and audio. The shared contract should be behavior and geometry inputs, not assumptions about either engine's widget tree.

Capture state snapshots and timed requests separately. A snapshot answers what is currently visible. A request answers what changed, when it starts, its target, duration, easing, and completion behavior. A renderer may sample the request over time. The runtime still owns whether that request blocks story progression.

### 5. Editor domain and presentation

The editor domain owns a document revision, selected row identity, command schema version, validation diagnostics, dirty state, and preview request. The editor view model maps those values to lists, parameter controls, warnings, and layout. The UI supplies user edits as document operations. An alternate UI should be able to replace the editor presentation while retaining the same document behavior.

Command definitions should separately describe known parameter names/types, defaults, editor control hints, validation rules, and runtime handler identity. These fields come from different source structures and may disagree. Preserve each source's evidence and record mismatches instead of treating one table as a complete schema. The [reconciled command catalog](commands/README.md) and [editor field candidates](commands/editor-field-candidates.json) are current evidence, not a finished schema.

Preview should create an isolated runtime session from the preceding story context plus the selected edit. It should show the selected command's effects and report unsupported dependencies. Leaving preview restores the prior session. This is a proposed boundary. The pinned editor directly resets controller state and calls methods, so it does not prove this isolated-session behavior.

## State ownership rules

| State | Owner | Presentation may do |
|---|---|---|
| Original Lua bytes, comments, literal spelling, unknown fields | Story document | Show source and diagnostics |
| Ordered rows, branch targets, runtime cursor, pending wait/jump | Runtime program and runtime | Display progress and send user input |
| Stage, actors, dialogue, choice, phone, menu, audio requests | Runtime domain | Compose visuals and sound from snapshots/requests |
| Selected editor row, temporary form values, dirty state | Editor domain/view model | Display and collect edits |
| Canvas size, widget tree, platform resources, render sampling | Presentation adapter | Implement platform-specific layout and effects |

Keep cross-boundary messages serializable and versioned. Do not pass Unity objects, React components, MobX stores, or Roblox instances into story semantics. That makes deterministic replay, document editing, renderer replacement, and source comparison possible in separate processes.

## Work still needed

- Reconcile all 72 catalogued names into command-specific inputs, outputs, blockers, state changes, assets, editor forms, and known gaps. The implementation index is only navigation.
- Specify the runtime state and event schemas, including cancellation, equal-time ordering, errors, and resuming dialogue, audio, video, and Live2D waits.
- Verify main-player and bubble-player entry paths separately and locate any other execution paths.
- Validate source-document behavior against the actual installed game's loader and Lua version.
- Obtain original-game frames and recordings, then compare player and editor output at 4:3, 2:1, and 20:9. The [visual validation contract](specifications/visual-validation.md) defines the required capture matrix.

These gaps are tracked in [open questions](open-questions.md). No source or installed game equivalence, full command coverage, or visual fidelity is implied by this architecture.

<details>
<summary>Clanker comment using OpenAI</summary>

`SetTalkShake` gives the runtime/presentation split a small concrete example: the story supplies a logical target, preset key, duration, and wait flag; the source resolves a dialogue-surface node and sends a preset payload to NovaAPI, while the duration/wait pair independently controls scheduler return. An alternate renderer should own its target mapping and motion implementation behind a presentation adapter. The 30 preset keys and editor controls are source observations; NovaAPI units, interpolation, and pixel output remain unknown. See [`set-talk-shake.md`](specifications/set-talk-shake.md).

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`SetTalk` demonstrates why raw source rows and runtime meaning need separate layers: a six-field declaration coexists with nine editor/runtime positions, four locale text fields, mode-dependent page paths, voice requests, and source labels that may conflict with runtime behavior. A portable runtime can resolve text and page events without owning a widget tree; presenter adapters map the 12 logical modes to local layouts. The [command contract](specifications/set-talk.md) records source facts and gaps.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`Clear` shows why a portable command needs both the original row and a versioned semantic mapping: the base declaration labels positions 3/4 as clear-talk/wait, while the editor and player use wait/clear-talk. Its clear events reach portrait, Live2D, and talk presenters; only the character-clear duration can suspend the story scheduler. `ClearStage` combines scene, transition, phone, character, talk, and audio reset requests but returns immediately. See the [Clear command contract](specifications/clear-commands.md).

</details>
