<details>
<summary>Clanker comment using OpenAI</summary>

# `SetTalk`: dialogue row, editor, and runtime contract

This contract describes the pinned `MakoStar/ss-lua` source at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](../sources.md#source-registry). It joins the existing text, page-progression, presentation-mode, and scheduler research into one command contract. It does not establish equivalence with the installed game or prove pixel fidelity.

## Schema observed in source

The base definition has six descriptors. The editor visualizer, parser, serializer, and player handler use nine positional fields. The declared character ID default is empty, while the editor's nil-row default is `avg3_100`; positions 7–9 are absent from the base declaration but carry three more language text fields. Preserve the actual row positions during import and export instead of deriving old story rows from the six-field declaration.

The runtime's [`AdjustMainRoleAvgCharId`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/utils.lua#L537-L549) supplies `avg3_100` only when the actor value is nil, and gender-selects between `avg3_100` and `avg3_101`. An empty string is returned unchanged. The declaration's empty-string default is therefore not the same runtime input as the editor's `avg3_100` nil-row default.

| Position | Meaning in editor/runtime | Base declaration default | Editor nil-row default | Evidence |
|---:|---|---|---|---|
| 1 | Talk presentation type, indices 0–11 | 0 | 0 | [`AvgCmdDefine.lua:1325–1379`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L1325-L1379), [`AvgCmdParamOptionDefine.lua:138–151`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L138-L151) |
| 2 | Actor ID; types 8 and 10 hide it in the editor, and parsing those types writes `"0"` | empty string | `"avg3_100"` | [`CmdInfo.lua:886–944`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L886-L944) |
| 3 | Chinese-female text field (`CnF`) | empty string | empty string | same editor and definition locators |
| 4 | Clear-page dropdown value | 1 | 1 | [`AvgCmdParamOptionDefine.lua:152–155`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L152-L155), [`Avg_4_TalkCtrl.lua:1048`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1048) |
| 5 | Voice name | empty string | empty string | [`Avg_4_TalkCtrl.lua:1049–1050,1256–1259`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1049-L1050) |
| 6 | Wait for voice completion | false | false | [`AvgCmdParamOptionDefine.lua:156–159`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L156-L159), [`Avg_4_TalkCtrl.lua:1048–1050`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1048-L1050) |
| 7 | Chinese-male text field (`CnM`) | not declared | empty string | [`CmdInfo.lua:886–944`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L886-L944) |
| 8 | Japanese-female text field (`JpF`) | not declared | empty string | same editor locator |
| 9 | Japanese-male text field (`JpM`) | not declared | empty string | same editor locator |

Runtime passes positions 3, 7, 8, and 9 to the locale/voice-language/gender fallback helper. The field labels are editor schema names, not guarantees that every locale stores text in the corresponding language field. See [dialogue text selection](dialogue-text.md).

The source option list has 12 talk-type entries. Their controller groups, text nodes, speaker-name behavior, subtitle paths, and white treatments are mapped in [talk presentation modes](talk-presentation-modes.md). Do not collapse this to a single dialogue-box type: the selected commission group uses types 6 and 7, and the Fleeting Glimmers slice uses types 0, 1, 8, and 9.

## Runtime behavior and timing

`SetTalk` adjusts the actor ID, chooses text from the four locale slots, checks special markers, applies text substitutions, and records the current clear mode, voice name, and voice-wait flag. It then selects the type-specific canvas/text/waiting nodes. The full mode routing is documented in [talk presentation modes](talk-presentation-modes.md) and in the pinned [`SetTalk` method](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1026-L1184).

Types 3 and 8 use subtitle timers. Type 3 also requests page sound and prefixes the speaker name when the speaker is not `none`; type 8 uses the center layout, records a voiceover log type, and interprets `==Off==` as a center-background switch. Type 10 uses the fullscreen group, adds `<alpha=#FF>` to each ordinary page, and has separate `==A...==` handling in `_ProcParagraph`.

The auto-duration marker is mode-sensitive. Type 3 replaces any matching marker with the literal error content `error: AutoParagraphSignal` before entering its subtitle path. Type 8 parses the marker as a subtitle duration and removes it. Type 10 keeps the marker through page splitting, then `_ProcParagraph` removes both the marker and fullscreen alpha tag, parses the number, and schedules the special line animation. Positive values set the special-paragraph flag and use `_ParagraphDoneEx`; nonpositive values use the ordinary paragraph-done callback with the absolute interval. These are source requests, not measured animation timings. See [`SetTalk` and `_ProcParagraph`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1026-L1264) and [`_ProcParagraph`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L804-L833). Invalid/non-numeric marker payloads are not validated in these paths.

An ordinary `SetTalk` prepares pages split by `==P==`, `==B==`, and `==W==`; the Talk controller controls reveal, voice completion, input, auto-play, and continuation. `SetTalk` returns `-1` in player and editor paths ([editor return](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1180-L1184), [player return](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1260-L1264)). The player therefore remains suspended until Talk-controller events continue it. Existing source comparisons are in [dialogue page progression](dialogue-page-progression.md) and [main AVG scheduling](execution-scheduler.md).

### Clear-page value discrepancy

The source option table orders the labels as `翻页时保留` (keep while turning page) then `翻页时清空` (clear while turning page). `CmdInfo` reads and writes the dropdown value directly at position 4. The runtime calls `_ClearTalk()` only when position 4 equals 0, both for subtitle completion and the final ordinary page. With the conventional zero-based dropdown mapping used by the other talk-type field, value 0 appears to clear and value 1 appears to retain, opposite the labels. The Lua runtime condition is verified; the visible host dropdown mapping is not, because the C# dropdown helper is outside this repository. Keep the raw value and surface this as a compatibility issue until an editor interaction or reference capture resolves it.

A nonempty voice name starts `WwiseVoice_PlayInAVG`. Position 6 controls whether line completion waits for the voice callback. The definition enum calls the boolean `WaitAudioDone`, while [`AvgEditorCtrl:SetAvgTalkVoice/GetAvgTalkVoice`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1865-L1878) calls the argument `canSkip` and binds it to a `togSkip` control. Runtime behavior is explicit (`true` means wait); the control's user-facing label still needs a capture or interaction check. The exact audio lookup and playback remain outside this source probe.

## Editor behavior

The command declares `preview = true` and is in standard preview group D ([group definition](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L545-L549)). The standard Preview button restores the stage, character, transition, talk, and menu history before it calls the Talk-controller method with temporary parameters ([preview dispatch](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1538-L1573)). The separate row-selection quick preview calls [`AvgEditorQuickPreview:QP_SetTalk`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgEditorQuickPreview.lua#L379-L483); it directly chooses a group, resolves a speaker, applies text fallback, strips preview markers, and handles selected mode-specific formatting. These are separate editor paths, and neither source path proves a faithful screenshot.

The extracted local `AvgEditorUI` form has a type dropdown, actor input, four locale text inputs, clear-page dropdown, voice input, and toggle in both the command-config and full-parameter grids. The two form records are `/forms/24` and `/forms/88` in [`editor-prefab-forms.json`](../commands/editor-prefab-forms.json). This is a hierarchy observation from the installed bundle, not an image or proof that the bundle matches the pinned Lua source.

The parser creates all nine positions. When type 8 or 10 is selected, it hides the actor input and replaces position 2 with `"0"`. The visualizer hides the actor input for those types but does not itself replace the existing position. The serializer escapes the actor ID and text fields through `Avg_ProcEnquotes`, but inserts the voice field directly into a quoted Lua string. A source-probe case with a quote in the voice name produces malformed Lua. Do not use the original serializer for arbitrary user strings without matching and testing its escaping behavior; keep loss-preserving document export separate from this editor helper.

## Source flow and portable boundary

```mermaid
flowchart LR
    Row[Original Lua SetTalk row] --> Doc[Loss-preserving document with raw positions]
    Doc --> Schema[Versioned SetTalk field mapping]
    Schema --> Runtime[Locale selection, marker handling, and page model]
    Runtime --> TalkState[Talk state plus voice and continuation requests]
    TalkState --> Adapter[Platform dialogue presenter]
    Adapter --> UI[Unity, React/MobX, Roblox, or another UI]
    Schema --> VM[Editor view model]
    VM --> EditorUI[Replaceable editor presentation]
    EditorUI --> Ops[Document edit operations]
    Ops --> Doc
```

Use a versioned semantic record for the nine observed fields while retaining source row positions and original spelling in the document layer. A platform-neutral runtime can emit the selected presentation mode, resolved text/pages, speaker metadata, voice request, and suspension events. A presenter can map those logical modes to local widgets and effects; React components, MobX stores, Unity objects, and Roblox instances should not enter command semantics.

The editor view model can expose the source controls as typed fields in any UI, while also showing diagnostics for the six-versus-nine declaration mismatch, p2 default conflict, p4 label/behavior conflict, and p5 escaping risk. Saving should preserve unsupported values and existing row structure through the separate story-document operations, rather than silently normalizing them through a partial command declaration.

## Fixture and corpus evidence

[`set-talk-row-audit.json`](../tests/set-talk-row-audit.json) is a non-executing scan of 3,356 pinned `_*/Config/*.lua` files. It parsed every file and found 277,105 `SetTalk` rows with no keyed parameter fields. Each parameter table has syntactic positions 1–7; position 5 is explicitly nil in 466 rows and position 7 in 306. A total of 276,047 rows have positions 8 and 9, so 1,058 rows lack both. Position 4 is raw `0` in 203,683 rows and `1` in 73,422. Position 6 is `false` in 276,489 rows, `true` in 150, and nil in 466. Counts include repeated localizations and stories.

| Type index | Corpus rows |
|---:|---:|
| 0 | 189,662 |
| 1 | 47,380 |
| 2 | 12,920 |
| 3 | 6,203 |
| 4 | 10 |
| 5 | 5 |
| 6 | 313 |
| 7 | 258 |
| 8 | 5,404 |
| 9 | 12,061 |
| 10 | 304 |
| 11 | 2,585 |

The requested raw Fleeting Glimmers slice is rows 357–635, with 63 `SetTalk` rows: types 0:11, 1:4, 8:39, and 9:9. The anchor is [row 381](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua#L4775-L4785), type 0, with `==W==` in the selected text. Its next rows are `Wait`, `CtrlChar`, and `SetGoOn` (382–384; [source lines 4788–4817](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua#L4788-L4817)). Position 4 is 1 in 48 slice rows and 0 in 15; positions 3, 5, 7, and 9 are empty, and position 6 is false for all 63. No row in this slice has a nonempty voice name.

The selected commission group 1 from `DP_multi01.lua` has four `SetTalk` rows, in types 6, 7, 7, and 6, alternating Amber `avg1_103` and Iris `avg1_111`. The first two source rows are at [lines 27–52](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/DP_multi01.lua#L27-L52); the remaining two are at [lines 65–110](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/DP_multi01.lua#L65-L110). Source row ordinals are 4, 5, 7, and 10; after group selection they are ordinals 3, 4, 6, and 9. All four use position 4 value 0, position 6 false, and empty positions 3, 5, 7, and 9. The whole file has 75 `SetTalk` rows across all groups, so keep group selection explicit. Both fixture hashes and the 12 mode routes are recorded in [`talk-modes.json`](../assets/viewer-ui/talk-modes.json).

## Reproduction and limits

```sh
/tmp/ss-unitypy/bin/python tools/audit_story_command_rows.py \
  --command SetTalk \
  --value-position 1 --value-position 4 --value-position 6 \
  --max-distinct-values 128 \
  --output research/tests/set-talk-row-audit.json
/tmp/ss-unitypy/bin/python tools/check_set_talk.py \
  --output research/tests/set-talk-command-results.json
/tmp/ss-unitypy/bin/python tools/map_talk_modes.py \
  --output research/assets/viewer-ui/talk-modes.json
```

The new probe executes the original declaration, editor helpers, initial content-marker guard, final-page clear decision, and a fullscreen marker call to `_ProcParagraph` using a synthetic page, with Lua 5.5 stubs. That case does not run type 10 end to end through `SetTalk`. Its `-1` return count is a static source check, not an executed return case. `map_talk_modes.py` executes only the SetTalk routing prefix. Text fallback, ordinary page splitting, and selected progression are checked by separate tools. None of these probes runs Unity layout, Wwise playback, host dropdown controls, Live2D, installed-build Lua, or rendered frames. No 1:1 visual or source/build-equivalence claim follows.

## Open questions

- Does the installed editor's clear-page dropdown use the conventional zero-based values implied by the Lua methods, or does its host helper invert the displayed mapping?
- What exact user-facing label and behavior does the installed `togSkip` control expose for position 6?
- Do editor/runtime validators reject talk-type indices outside 0–11? The handler has no fallback group before dereferencing the selected canvas.
- Can the editor's save path preserve old six-field rows and all nine-field rows without rewriting unrelated source text?
- Do the installed Unity assets match this source version, and how do all 12 modes adapt at 4:3, the 2:1 Talk-prefab reference, and 20:9?

</details>
