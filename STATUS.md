# Agent handoff

Goal: Research a faithful 1:1 recreation of Stella Sora's AVG player and editor, including commands, visuals, animation, audio and behavior. Specify platform-neutral domain behavior and separation from presentation. React + MobX is a target; other renderers, including Roblox, should be possible. Original story Lua import/edit/export compatibility is required. Research is the present scope; a later product is not authorized by this note alone.

Initial demo target: Fleeting Glimmers, starting with the two spoken lines before “The water is at perfect temperature...” and ending at the end of the disc. See fleeting-glimmers-research.md for identified boundaries and evidence. The earlier mockup is not a 1:1 reconstruction and must not be presented as one. No faithful demo video has been completed.

Pre-roll inventory: `tools/inventory_preroll.py` records all 356 source rows preceding the requested starting line; see `research/stories/fleeting-demo-trace.md`. It identifies relevant earlier background, character and sound commands but does not execute them or prove initial visual/audio state.

Sources: https://github.com/MakoStar/ss-lua, examined at commit 3992508e999f96ea1bde3585d6a1c232d03a3d15; installed game assets at /srv/StellaSora. A temporary checkout exists at /tmp/ss-lua-research and UnityPy environment at /tmp/ss-unitypy, but neither should be assumed persistent. Unity bundles contain AVG editor and player prefabs, not only loose textures.

Open tasks: establish complete command inventory against editor and runtime; trace and model demo commands and prior state; recover prefab layouts, character composition, animations and audio; obtain reference images or recordings; verify fidelity; produce agent-usable research and architecture. Distinguish verified findings from inference. An OpenCode Muse Ember 1.1 Free delegate recommended an evidence-based, source-pinned structure; the initial scaffold is in research/. Its numerical claims and proposed semantics remain unverified until independently checked.

Progress: `tools/inventory.py` generated `research/commands/candidate-inventory.json` from definitions, editor methods, candidate handler names and localized configs. It is a text scan rather than a parser. Fourteen story command names lack same-named definition entries, so the definition table alone is not exhaustive. Next: inspect dispatch and validate the discrepancies, then build a runtime/asset trace of the requested demo.

Unity prefab research: extracted hierarchies for Avg_4_Talk, AvgEditorUI and SetTalk editor command grid using tools/extract_prefab_hierarchy.py. These are structural exports only, not screenshots or faithful rendering. Next recover image/font references, complete component properties, animation and actual scene activation; compare against running-game reference.

Additional user-requested rendering and compatibility target: commission completion dialogue with two characters, using `DP_multi01.lua` group `1` as the initial concrete fixture. See `research/stories/commission-dialogue.md`. No faithful rendering has been produced yet.

Demo asset correction: `view_sea_underwater` does not appear in the Fleeting Glimmers source; the earlier missing-asset claim was based on an incorrect trace. The requested source slice refers to `4055_B`, resolved as `Disc/4055/4055_B`. A scan found candidates for all nine distinct source-resolved background paths in the slice, including multiple installed versions of some assets. See `research/stories/fleeting-demo-trace.md`, `research/assets/fleeting-image-discovery.json`, and `research/specifications/background-assets.md`. Extracted sprites and Willow pose b remain unvalidated against rendered game frames. No faithful scene or video exists.

StellaSoraBot follow-up: reviewed commit `4bc0b8d2408081d87cfed6e69df2da87a3169191`; used its documented body/face alignment approach to assemble two Willow expressions from installed assets. See `research/assets/stellasorabot.md` and `tools/compose_portrait.py`. This validates a plausible sprite assembly only; game-space layout and reference fidelity remain open. The bot also has Live2D export/viewing and story-audio extraction worth investigating for the commission and video fixtures.

Scope clarification: the primary deliverable is the comprehensive, implementation-independent specification; the demo and reusable tooling test and refine it. A first executable source comparison now validates group-selection edge cases, including the commission fixture and original `End` retention. See `research/specifications/group-selection.md` and `research/tests/group-spec-results.json`. This does not yet establish full runtime or visual fidelity.

Visual review requirement: compare game and recreation at 4:3, the observed 2160×1080 talk-prefab reference, and 20:9, for both story fixtures and applicable editor views. See `research/specifications/visual-validation.md` and `research/tests/aspect-ratio-matrix.json`. The inspected talk prefab's 2:1 reference is not proof of a global game/editor default. No paired captures or faithful demo video exist yet.

Frame comparison: `tools/compare_frames.py` generates unresized RGB/alpha difference images and exact channel statistics with caller-provided metadata; synthetic checks pass. The supplied `/srv/StellaSora` data tree has no identified game executable and no game process was running during inspection. Original reference frames and a faithful renderer remain missing.

User confirms the game accepts all three aspect ratios across devices. Precise adaptation and capture dimensions still need measurement. The active goal is the specification and its visual, reusable test pipeline, not an isolated demo.

Story compatibility: `research/specifications/story-document.md` distinguishes original serializer behavior from the required loss-preserving replacement. `tools/check_editor_save.py` tested the original serializer. `tools/story_document.py` now provides a narrow non-executing source-span editor for existing scalar literals; see `tools/check_story_document.py` and `research/tests/story-document-results.json`. Full lossless editing, row insertion/deletion/moves, broader Lua syntax support and installed-game loading remain unimplemented or unverified.

The source-span editor now supports direct negative numeric literals and unmodified `--copy` export. Both fixture copies were byte-compared; `tools/check_signed_story_edit.py` tests the real row 522 rotation, repeat edits, and rejection of function calls or embedded comments. It still does not support general expressions or structural row edits.

Command reconciliation: `tools/reconcile_commands.py` evaluated the trusted Lua definitions, main-player dispatch and 3,356 localized configs without reported load errors; see `research/commands/reconciled-commands.json` and its README for limits. The two corpus commands absent from main-player dispatch are used by a separate bubble dialogue panel; source-based initial specification is `research/specifications/bubble-player.md`. Five selection cases pass in `research/tests/bubble-selection-results.json`; bubble timing, visual fidelity, and full command behavior remain open.

Editor prefab reconciliation: `research/commands/editor-prefab-forms.json` identifies the extracted editor grids and their descendant control paths, and compares names against the source catalog. It is structural evidence only; cross-version equivalence, exact UI and command behavior remain unverified.

Editor field mapping: `tools/map_editor_fields.py` joins 228 direct `ParseParam` assignments from 41 commands to candidate prefab controls; see `research/commands/editor-field-candidates.json`. This text scan is not exhaustive and does not prove bindings or behavior.

Character pipeline: `research/specifications/character-portraits.md` describes sprite rendering, source position formula, portrait fade behavior and demo points. `tools/extract_character_offsets.py` exported raw Willow offsets; `tools/check_character_position.py` and `tools/check_portrait_switch.py` exercise source logic. `GetOffsetData` implementation, actual canvas widths, screen placement and game-frame comparisons remain unverified.

Background controls: `research/specifications/background-controls.md` records stage routing, image replacement, transform parameters and initial offscreen geometry. `tools/check_background_control.py` probes six cases against the pinned Lua method with stubbed engine calls, including two consecutive real fixture commands. Runtime tween overlap, shader math, final viewport composition and original-game comparisons remain open.

Stage layout: `research/specifications/stage-layout.md` records source stage sizes, editor canvas override, mask controls and distinction between stage and background transforms. `tools/check_stage_sizes.py` probes the original size method with synthetic dimensions. Actual device canvas values and rendered comparisons remain open.

Main-player scheduler: `research/specifications/execution-scheduler.md` describes observed cursor, handler return, timer, jump and speed semantics plus style-dependent transition durations. `tools/check_scheduler.py` checks six cases against extracted original methods using fake timers and scene handlers, including Fleeting Glimmers rows 520–530. Full dialogue completion, engine timing, timer races, input, rendering and installed-build equivalence remain open.

Dialogue text: `research/specifications/dialogue-text.md` records locale/gender/voice-language fallback, text markers and initial timing observations. `tools/check_dialogue_fallback.py` checks nine source cases and two fixture lines. Actual audio, text shaping, full page completion and game comparison remain open.

Audio commands: `research/specifications/audio-commands.md` records Wwise event naming, voice callback waits and fixture audio requests. Five source-method cases are checked by `tools/check_audio_commands.py` with mocked Wwise; actual assets, sound playback and callback timing remain open.

Audio discovery: `research/assets/fleeting-audio-discovery.md` records isolated wwiser scans, candidate mappings and repeatable WAV decoding for five of six sound names and both music states in the demo slice. The missing stop event, bus warnings, runtime state selection, looping, mixing and game comparison remain open.

Pre-roll audio: `tools/map_wwise_events.py --preroll` and the optional streamed-media input to `tools/decode_wwise_candidates.py` found and decoded ten of eleven sound names preceding the demo boundary. Stop-event matching and actual playback state still require runtime verification.

Ordinary choices: `research/specifications/ordinary-choices.md` records option text selection, history-dependent visibility, branch targets, rollback, input and source tween requests. Six checks in `research/tests/choice-results.json` exercise original methods with stubs, including a real story choice; preprocessing, actual timers, animation, other choice types and game comparisons remain unverified.

Choice-target pipeline: `tools/choice_targets.py` indexes typed target keys for ordinary, phone, major and personality choices, stopping at the first `End`; see `research/specifications/choice-target-indexing.md`. Independent indexes matched the original preprocessor for 3,356 localized configs with fresh stubbed panels and filtered/synthetic cases. A reused-panel probe also found retained ordinary targets but reset phone targets. This is not branch execution or visual validation.

Visual asset review: `research/visuals/README.md` links eight labeled sheets of extracted Fleeting Glimmers backgrounds, Willow pieces and viewer UI sprites. `tools/asset_contact_sheet.py` regenerates them from PNGs; a repeat Willow generation matched byte-for-byte. These are asset previews, not in-game screenshots, rendered scenes or aspect-ratio comparisons.

Talk presentation: `research/specifications/talk-presentation-modes.md` and `research/visuals/talk-mode-asset-map.png` map 12 source SetTalk types to extracted prefab nodes and sprite candidates. Routing-prefix probes pass; the Fleeting slice contains 63 SetTalk rows in four modes and the selected commission group contains four in modes 6 and 7. No Unity layout, animation or game comparison is established.

Dialogue progression: `tools/dialogue_pages.py` independently implements ordinary page splitting and matched original Lua on 16 synthetic cases and 612 fixture text fields. Seven source-method probes cover selected Wait, SetGoOn, voice, click and subtitle paths. The real anchor line yields a Wait page followed by a Paragraph, with intervening Wait and CtrlChar story commands. See `research/specifications/dialogue-page-progression.md`; actual timers, Tween callbacks, full text processing and rendering remain unverified.

Story structural editing: `tools/story_document.py` now supports non-executing syntactic row insertion, deletion and movement with separate output. Twenty real-fixture operations preserve other evaluated rows under Lua 5.5; synthetic tests cover separators, comments, CRLF and invalid input. External trivia stays at its source position and does not follow moved rows. Game-loader validation, arbitrary Lua and stable identities remain open.

Command source locator: `research/commands/implementation-index.md` links all 72 catalogued names to main-player methods or separate bubble-player evidence, with editor-form matches and usage counts. All 70 main-player method spans were independently checked against source headers and hashes; generated output repeats byte-for-byte. Delegated behavior and comprehensive command semantics/visuals remain open.

Commission Live2D: `research/specifications/character-live2d.md` records source behavior and the distinction between scheduler return and 0.75-second transitions. Seven stubbed original-Lua probes pass; `tools/inventory_live2d.py` records model and clip pointers for both fixture characters and raw offsets were exported. External model/clip CAB owners, actual Live2D rendering and game capture remain unresolved.

Commission playback update superseding the previous pointer investigation. Resolved both models, verified motion slots, exported the original Cubism files and generated a repeatable isolated clip from DP_multi01 row 8. See research/visuals/commission-live2d/README.md and research/specifications/character-live2d.md. The 503-row English audit found 16 spelling mismatches and eight requests for an unresolved bundle. Nine source probes pass. Remaining work includes installed engine alias handling, offsets, camera mapping, transitions, emoji, dialogue UI and audio, both complete fixture videos, game captures and aspect comparisons.

Dispatch mapping verified in research/stories/commission-dialogue.md. Every installed performance record mapped to a pinned English story group with matching actors. Performance 90101 selects the requested two-character group. All 350 possible rolls were exercised for team [103,111]. The surrounding reward panel lifecycle is documented from Lua and awaits runtime validation.

Linear replay now has a repeatable timing check with an authored fixture and the pinned story trace. It verifies pre-roll overlap, the anchor page continuation, head-frame clip waits, transition timing, and termination. See `research/specifications/linear-replay.md` and `research/tests/linear-trace-results.json`. Rendering across the three viewport ratios remains unverified.

Architecture now distinguishes pinned source behavior from the proposed portable boundaries between Lua document, runtime program, scheduler/domain state, platform presenters, editor document operations and editor view models. It records the main and bubble entry paths, editor preview/save behavior, and specific unresolved guarantees in `research/architecture.md`. The 72-name behavioral catalog and original-game visual comparisons remain incomplete.

The 72-name implementation index now joins to `research/commands/behavior-coverage.md`, a generated family checklist with source, editor-form, related-spec and selected-probe links. Its exact source-name join is enforced by `tools/build_command_coverage.py --check`. Every command's full schema/effects/editor contract is still open.

Phone commands now have an initial field and scheduler spec. The corpus scan found `SetPhone` runtime mode 4 in 30 rows although the editor option list has four values, and confirmed `SetPhoneMsg` has six declared fields but nine runtime/editor slots. Selected methods pass mocked-source checks. See `research/specifications/phone-presentation.md`, `research/tests/phone-schema-audit.json`, and `research/tests/phone-command-results.json`. The phone prefab export is structural evidence only.

Phone reply choices now have a separate runtime, editor and domain contract in `research/specifications/phone-choices.md`. The audit covers all six phone commands and expands loop-indexed fields; it found an eight-slot `SetPhoneMsgChoiceBegin` form against a four-slot declaration, plus a missing `ReplyEmoji` enum name. None of the 3,905 choice items in the scanned corpus starts with `emoji_` or `pic_`; the missing-enum branch is only synthetic so far. Selected choice paths pass mocked-source checks. The existing `PM15601.lua` phone chat now exercises the reusable target-index pipeline at `research/stories/phone-choice-fixture-targets.json`. Phone-chat process advancement and actual screen/editor rendering remain outside the probe.

Intro cards and scene headings now have command-level contracts for `SetIntro`, `SetSceneHeading`, and `NewCharIntro`. A deterministic audit loaded all 3,356 source configs without failures and found a four-field `SetIntro` declaration with five-field editor/runtime behavior; selected probes cover the deferred skip modal, heading timers, character portrait path, and editor intro preview. Extracted intro/time sprite sheets and prefab paths are documented, but there is no assembled screenshot, aspect-ratio comparison, installed-build equivalence, or complete command catalog claim. See `research/specifications/intro-and-scene-headings.md`.

Transitions and video now have a command-family spec for `SetFilm`, `SetTrans`, `SetWordTrans`, and `PlayVideo`, with source-backed editor fields, scheduler effects, event flow, and proposed portable intents. The audit loaded all 3,356 configs and found the editor style enum stops at 4 while story/runtime paths use 5–7; it also found a seven-value blank `PlayVideo` editor default against eight-field runtime/parser behavior. Selected methods pass mocked-service probes, and the installed transition prefab hierarchy is recorded. Rendered transition frames, AVPro playback, viewport comparisons, editor preview behavior for all four commands, and source/build equivalence remain unverified. See `research/specifications/transitions-and-video.md`.

`SetCameraAperture` now has its own spec and deterministic audit/probe. The source shows two independent controls: a boolean command immediately scales the inner frame subtree, while the `SetTrans` event fades the parent CanvasGroup using the original story duration. The 3,356-config scan found 180 rows split evenly between true and false. The installed talk-prefab hierarchy and its two sprite assets are recorded with the bundle hash; actual compositing and aspect-ratio behavior remain unverified. See `research/specifications/camera-aperture.md`.

<details>
<summary>Clanker comment using OpenAI</summary>

`SetGoOn` now has a command contract and a reusable non-executing Lua row scanner. The pinned method advances only a current `Wait` dialogue page, then returns `-1` in every path. The editor declares no fields or preview, and serializes a bare command row. The scanner parsed all 3,356 pinned config files and found 72,929 `SetGoOn` rows, all without `param`; the seven existing dialogue progression probes include Wait and non-Wait cases. Engine callback timing, invalid page states, gamepad focus behavior and installed-build equivalence remain open. See `research/specifications/set-go-on.md` and `research/tests/set-go-on-row-audit.json`.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`End` now has a source-pinned lifecycle/editor contract and deterministic probe. It records the one-second curtain fade path, immediate no-background finalization, bare editor serialization, and the final row of Fleeting Glimmers. The reusable scanner found 3,366 rows across 3,356 parsed configs, all without a `param` table. Timer passage, installed-build equivalence, and screenshots remain open. See `research/specifications/end-command.md`.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`SetMainRoleTalk` now has a command-level specification for its five head modes, actor events, mask fade, scheduler wait, editor fields and source mismatch. A syntax audit parsed all 3,356 pinned configs and found 112,229 nine-value rows, while the base declaration has eight descriptors. Seven mocked Lua cases pass. The installed editor form is structural evidence; actual event receivers, frame output, source/build equivalence and the 4:3/2:1/20:9 comparisons remain open. See `research/specifications/set-main-role-talk.md` and `research/tests/main-role-talk-command-results.json`.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`SetTalkShake` now has a command and editor contract plus reusable source probes. The declaration has four fields with defaults `0, "", 1, true`, while the editor nil default is `0, "none", 0, false`. The source maps six dialogue targets and 30 shake keys; the corpus audit found 6,159 rows across 3,356 parsed configs, all with wait false. The source-method probe covers all six targets and selected preset branches. NovaAPI motion, installed-build equivalence, and rendered comparisons are still open. See `research/specifications/set-talk-shake.md`.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`SetTalk` now has a command contract, deterministic source probe, and 3,356-file row audit. The base declares six positions while the editor/runtime use nine; 1,058 corpus rows omit positions 8 and 9. The probe checks editor mapping, the mode-sensitive auto marker, and the source clear-page condition. Existing routing, text, page, and progression checks remain separate; clear-page dropdown mapping and game/editor screenshots still need host validation. See `research/specifications/set-talk.md`.

</details>

<details>
<summary>Clanker comment using OpenAI</summary>

`Clear` and `ClearStage` now have a source-backed contract and reusable probes. The pinned source shows a base-declaration versus editor/runtime position conflict for `Clear` parameters 3 and 4. A non-executing audit found 10,227 rows across 3,356 configs, and the Fleeting slice's row 494 exercises both clear flags with zero duration. Unity listeners, audio playback, editor reachability, and visual comparison remain open. See `research/specifications/clear-commands.md`.

</details>
