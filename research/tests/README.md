# Verification plan

- Command coverage registry: regenerate `research/commands/behavior-coverage.md` from `implementation-index.json` and `coverage-map.json`, then run `python3 tools/build_command_coverage.py --check` to require exactly one family per catalogued command and valid local research links. Family probes listed in the report remain explicitly partial.
- Phone schema and behavior: [`phone-schema-audit.json`](phone-schema-audit.json) scans six phone command shapes plus choice payload prefixes across trusted pinned definitions and story configs; [`phone-command-results.json`](phone-command-results.json) probes selected original Lua methods with stubs. Specs: [phone-presentation.md](../specifications/phone-presentation.md) and [phone-choices.md](../specifications/phone-choices.md).
- Intro and scene-heading behavior: [`intro-schema-audit.json`](intro-schema-audit.json) compares declaration/runtime/editor fields for `SetIntro`, `SetSceneHeading`, and `NewCharIntro` across the pinned locale/config glob; [`intro-command-results.json`](intro-command-results.json) probes heading timers, deferred intro/skip behavior, character reveal construction, and the `SetIntro` quick preview. Scope and caveats are in the [specification](../specifications/intro-and-scene-headings.md).
- Transition/video behavior: [`transition-schema-audit.json`](transition-schema-audit.json) compares declarations, editor fields/defaults, runtime reads, and corpus values for four commands; [`transition-command-results.json`](transition-command-results.json) probes selected original methods with mocked host services. It does not validate rendered animation, AVPro playback, or installed-build equivalence. See the [transition/video specification](../specifications/transitions-and-video.md).
- Camera aperture: [`camera-aperture-schema-audit.json`](camera-aperture-schema-audit.json) audits source/editor fields, preview routing, and all 3,356 localized configs; [`camera-aperture-command-results.json`](camera-aperture-command-results.json) probes the original geometry and alpha handlers. It pairs with the SetTrans event checks in `transition-command-results.json`; no Unity animation or source/build match is established. See the [specification](../specifications/camera-aperture.md).

- Architecture boundary: [source observations and proposed domain/presentation split](../architecture.md). This design note cites source locators; it is not an executable implementation or conformance result.

- Catalog coverage: reconcile source definitions, handlers, prefab entries and all observed corpus commands; flag unresolved differences.
- Story compatibility: parse and export without losing Lua values, order, nil positions or unknown fields; compare parsed structures and test real game loading where practical.
- Experimental source edits: [fixture and parser-survey results](story-document-results.json), with explicit limitations in the [document specification](../specifications/story-document.md). This is not complete Lua round-trip or installed-game validation.
- Signed literal edits: [results](signed-story-edit-results.json); the Fleeting Glimmers background rotation at row 522 can be edited repeatedly while preserving surrounding source, while function calls and embedded comments are rejected. `--copy` was also checked with byte comparisons for both fixtures.
- Original editor save probe: [results](editor-save-results.json) and [document contract](../specifications/story-document.md). Both story fixtures retained evaluated Lua-table values in this probe; synthetic cases demonstrate original editor loss. This is not yet a lossless import/export test.
- Demo: assert anchor and end boundaries; compare replay-derived initial state, command order and text against source.
- Runtime: deterministic clock and trace tests for blocking, concurrency, events, interpolation and audio.
- Presentation: compare reference game screenshots, video frames, timing, animation and audio against outputs from each renderer, with documented tolerance and build/version.
- Aspect-ratio matrix: [4:3, authored talk-prefab reference 2:1, and 20:9](aspect-ratio-matrix.json); see [visual validation contract](../specifications/visual-validation.md). The demo also provides paired visuals for user review. No matched captures exist yet.
- Commission conversation: render and compare the complete two-character Amber/Iris group 1 from `DP_multi01.lua`; test group selection, Live2D motion/emoji, left/right dialogue and Lua round trips. See [commission-dialogue.md](../stories/commission-dialogue.md).
- Executable spec check: `tools/check_group_spec.py` compares the group-selection contract with the original pinned Lua implementation on the commission fixture and synthetic edge cases. See [results](group-spec-results.json) and [contract](../specifications/group-selection.md). This checks selection only, not playback or rendering.
- Bubble selection: `tools/check_bubble_selection.py` compares a separate bubble-selector contract with the original source on `BBm00_01.lua` and synthetic groups. See [results](bubble-selection-results.json) and [contract](../specifications/bubble-player.md).
- Character positioning and face changes: [position checks](character-position-results.json) and [portrait-switch checks](portrait-switch-results.json), scoped in the [portrait specification](../specifications/character-portraits.md). These use synthetic widths and stubbed Unity services; they are not pixel comparisons.
- Background controls: [source-method probes](background-control-results.json) and [specification](../specifications/background-controls.md). Six cases run the original Lua method with stubbed engine calls; they do not execute tweens or validate rendering.
- Scheduling: [source-method probes](scheduler-results.json) and [specification](../specifications/execution-scheduler.md). Six cases include fixture commands and a source transition with fake timers and scene handlers; clock passage and rendering are not exercised.

- Ordinary choices: [source-method probes](choice-results.json) and [specification](../specifications/ordinary-choices.md) cover one real choice and selected history, visibility, localization and branch cases with UI stubs.

- Choice target indexing: [corpus and edge-case comparison](choice-target-results.json), [specification and reproducible tool](../specifications/choice-target-indexing.md). This covers four static target maps and the first `End` under a fresh panel; it does not execute branches.

- Dialogue page segmentation and continuation: [segmentation comparisons](dialogue-pages-results.json), [source progression probes](dialogue-progression-results.json), and [scope](../specifications/dialogue-page-progression.md).
<details>
<summary>Clanker comment using OpenAI</summary>

- `SetGoOn` command-row audit: [set-go-on-row-audit.json](set-go-on-row-audit.json) scans the pinned 3,356-file config corpus without executing Lua; the [command contract](../specifications/set-go-on.md) documents its zero-field editor form and Wait-page progression. The existing dialogue progression probe includes Wait and non-Wait cases. This does not validate engine callbacks, installed-build equivalence or visuals.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

- `End`: [`end-row-audit.json`](end-row-audit.json) scans the pinned config corpus without executing Lua; [`end-command-results.json`](end-command-results.json) probes the final Fleeting Glimmers row and the original runtime/editor/curtain methods with Lua 5.5 stubs. The [contract](../specifications/end-command.md) covers both the one-second curtain path and immediate no-background finalization. Timer passage and rendered game pixels remain unverified.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

- `Clear` and `ClearStage`: [`clear-row-audit.json`](clear-row-audit.json) scans pinned literal story rows; [`clear-command-results.json`](clear-command-results.json) probes original panel/editor methods with Lua 5.5 stubs and includes the Fleeting Glimmers row. The [command contract](../specifications/clear-commands.md) records the declaration/editor/runtime boolean order conflict and unexecuted listener, tween, audio, host editor and pixel limits.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

- `SetMainRoleTalk` corpus audit: [set-main-role-talk-row-audit.json](set-main-role-talk-row-audit.json) records raw literal frequencies for positions 1–9 across 3,356 pinned configs. [main-role-talk-command-results.json](main-role-talk-command-results.json) runs seven selected original Lua runtime/editor cases with mocked services. Scope and remaining mismatches are in the [command specification](../specifications/set-main-role-talk.md); neither artifact validates Unity output or installed-build equivalence.

</details>

- Structural story edits: [fixture and synthetic results](structural-story-edit-results.json) and [byte/comment rules](../specifications/story-document.md).

- Command implementation locator: [source span and selected join checks](command-implementation-index-results.json); the [index](../commands/implementation-index.md) remains a navigation aid, not complete behavioral coverage.

<details>
<summary>Clanker comment using OpenAI</summary>

- `SetTalkShake`: [`set-talk-shake-row-audit.json`](set-talk-shake-row-audit.json) scans the 3,356 pinned config files without executing Lua; [`set-talk-shake-command-results.json`](set-talk-shake-command-results.json) probes the original controller and editor methods with mocked effect/UI services. See the [command specification](../specifications/set-talk-shake.md). The audit is literal-table coverage, and the probe does not run NovaAPI motion or validate pixels.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

- `SetTalk`: [`set-talk-row-audit.json`](set-talk-row-audit.json) scans the pinned config corpus without executing Lua; [`set-talk-command-results.json`](set-talk-command-results.json) probes the original declaration/editor methods, marker guard/page path, and final-page clear condition with Lua 5.5 stubs. Existing [mode routing](../assets/viewer-ui/talk-modes.json), [text fallback](dialogue-fallback-results.json), [page segmentation](dialogue-pages-results.json), and [progression](dialogue-progression-results.json) checks cover related paths. The [command contract](../specifications/set-talk.md) lists limits; no game pixels or host editor interaction are validated.

</details>
