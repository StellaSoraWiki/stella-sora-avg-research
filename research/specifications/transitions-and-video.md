# Transitions, film masks, intertitle, and video

This specification covers `SetFilm`, `SetTrans`, `SetWordTrans`, and `PlayVideo` in `MakoStar/ss-lua` at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](https://github.com/MakoStar/ss-lua/tree/3992508e999f96ea1bde3585d6a1c232d03a3d15). It separates source behavior from a proposed renderer-neutral contract. The transition prefab hierarchy was extracted from `/srv/StellaSora`; it is not proof that installed assets match the pinned source.

## Source locators

| Evidence | Pinned source location |
|---|---|
| Runtime transitions, text overlay, video events | [`Avg_3_TransitionCtrl.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L131-L430) |
| Story command cursor and negative-return suspension | [`AvgPanel.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L740-L779) |
| Editor form parsing, serialization, and defaults | [`CmdInfo.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L314-L407), [`PlayVideo`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L2252-L2291) |
| Declared fields and style choices | [`AvgCmdDefine.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L479-L597), [`AvgCmdParamOptionDefine.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L94-L102) |
| Standard editor preview dispatch | [`AvgEditorCtrl.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L544-L555), [`preview routing`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1538-L1573), [`quick-preview dispatch`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgEditorQuickPreview.lua#L379-L385) |

## Command summary

| Command | Effective parameters | User-facing result | Scheduler result |
|---|---|---|---|
| `SetFilm` | 1 direction, 2 ease, 3 duration, 4 wait | Animates two top/bottom mask rectangles to create or remove a film-bar overlay | Returns duration only when wait is true and duration is positive |
| `SetTrans` | 1 close/open, 2 style, 3 effect key, 4 ease, 5 clear characters, 6 clear talk, 7 duration, 8 wait, 9 transition preset key | Fades a black/white curtain or runs one of six authored transition animations; can clear characters and talk | Returns supplied duration for waiting styles 0/1; built-in styles 2–7 replace duration and force wait |
| `SetWordTrans` | 1 text, 2 duration, 3 wait | Shows processed text in left/right text nodes and logs a voiceover entry | Duration `<= 0` becomes the clip duration; returns a positive wait only when requested |
| `PlayVideo` | 1 style, 2 effect key, 3 ease, 4 transition preset, 5 clear characters, 6 clear talk, 7 duration, 8 video resource | Clears the current AVG scene/audio, transitions to an AVPro video, then transitions back | Returns `-1` and resumes from video events |

The first two commands have base entries in `AvgCmdDefine.lua`; `SetWordTrans` and `PlayVideo` do not. All four have `CmdInfo` editor methods, and all four resolve to runtime methods. The missing declarations and one short editor default tuple are compatibility facts, not permission to infer that a separate, uninspected schema does not exist.

## `SetFilm`

The command uses `p1 = 0` for entering the film mask and nonzero for leaving it. The editor offers the `InOut` choices, an easing dropdown, a duration field, and a wait toggle. The source calculates mask height once from the prefab rectangle height and `(1 - 808 / DESIGN_SCREEN_RESOLUTION_HEIGHT) / 2`, then starts both `imgUpMask` and `imgDownMask` from zero or the computed height and animates them to the opposite state. On exit, the film-mode root is disabled by the lower mask tween’s completion callback.

`SetFilm` returns the supplied duration only if `p4 == true` and `p3 > 0`; the tween always starts. The command’s editor default is `{0, firstEase, 1, true}` and its declaration, parser, serializer, and visualizer all use four fields.

At a synthetic design height of 1080 and rectangle height of 1080, the probe obtains 136 pixels for each mask. The installed prefab’s runtime rectangle height and actual device layout have not been measured. `AvgEditorCtrl` places `SetFilm` in preview group C, where it is dispatched to the transition controller after editor state restoration.

## `SetTrans`

### Fields and style routing

| Index | Meaning | Editor input |
|---:|---|---|
| 1 | `0` close/cover, `1` open/reveal | `dd_OpenClose` |
| 2 | Transition style | `dd_Style` |
| 3 | Transition effect resource key | `input_EftResName` |
| 4 | Easing | `dd_EaseType` |
| 5 | Clear characters on completion | `tog_ClearAllChar` |
| 6 | Clear talk immediately | `tog_ClearAllTalk` |
| 7 | Duration | `input_Duration` |
| 8 | Wait for transition | `tog_Wait` |
| 9 | Named preset key | `dd_KeyName` |

Styles 0 and 1 use a black or white curtain (`style` value becomes the RGB value). When the effect key is the string `"0"`, the curtain fades directly. Otherwise the controller loads the named transition preset, configures the UI effect, resolves the transition texture, and animates its effect factor. The preset lookup falls back to `default` when the key is missing or unknown. The source editor hides the effect-resource and ease inputs for style values above 1.

For style values above 1, runtime uses `AvgTrans_1` through `AvgTrans_6`, chooses `tIn` for close/cover and `tOut` for open/reveal, overrides the supplied duration with this table, and forces waiting:

| `p2` style value | Animator | Close duration | Open duration |
|---:|---|---:|---:|
| 2 | `AvgTrans_1` | 0.600 s | 0.267 s |
| 3 | `AvgTrans_2` | 0.500 s | 0.400 s |
| 4 | `AvgTrans_3` | 1.167 s | 0.800 s |
| 5 | `AvgTrans_4` | 0.267 s | 0.400 s |
| 6 | `AvgTrans_5` | 0.767 s | 0.700 s |
| 7 | `AvgTrans_6` | 0.400 s | 0.500 s |

`p6` raises `AvgClearTalk` immediately. `p5` raises `AvgClearAllChar` when the transition timer completes; if duration is nonpositive, `_Done` runs immediately. Every call raises `AVG_SetCameraAperture` with the original supplied duration. For built-in styles, the controller changes the actual transition duration and forces wait before raising that event, so its event’s duration argument can differ from the scheduler return. The Talk controller separately gates camera-frame geometry and fades its parent CanvasGroup; see the [camera-aperture contract](camera-aperture.md).

### Source and editor mismatch

The declared `TransStyle` option list contains values 0–4 (black, white, and three named styles). The runtime has six built-in animation routes for values 2–7, and the source corpus contains 315 `SetTrans` rows with values 5, 6, or 7. The editor declaration therefore does not describe every style value present in story files. The runtime source probe exercises style 7 and confirms it selects the sixth animator and replaces the requested duration with 0.4 seconds for close/cover.

The corpus audit found 72,694 rows; 2,015 have a nil `p9`, for which the runtime uses the `default` preset. The editor default form supplies `"default"`. Missing-vs-explicit default spelling still matters to a loss-preserving Lua editor.

## `SetWordTrans`

The editor has three custom fields despite no `AvgCmdDefine.lua` entry: `input_WordTrans`, `input_Duration`, and `tog_Wait`. The custom visualizer default is `{"", 0, true}`. Runtime processes `p1` with the current text language and writes it to both `tmpWordTrans_L` and `tmpWordTrans_R` under `goWordTrans`. It plays `wordTrans_in` and hides the overlay after that clip’s duration, regardless of the requested `p2`/wait setting.

If `p2 <= 0`, the scheduler duration is replaced with the animation clip length. If `p2 > 0`, the scheduler may wait for that supplied duration. If `p3` is false, the handler returns zero and the story continues while its independent hide timer remains armed. It also records the processed text as a `Voiceover` log item with story ID `"0"` and empty voice name. Five rows in the scanned corpus use duration 0 and wait true, so the source path uses animation length for each of those rows.

## `PlayVideo`

### Effective fields and editor default defect

The custom parser, serializer, visualizer with populated parameters, and runtime all use eight fields:

| Index | Meaning | Editor control |
|---:|---|---|
| 1 | Style (mapped to `SetTrans` style) | `dd_Style` |
| 2 | Transition effect resource key | `input_EftResName` |
| 3 | Easing | `dd_EaseType` |
| 4 | Transition preset key | `dd_KeyName` |
| 5 | Clear characters before playback | `tog_ClearAllChar` |
| 6 | Clear talk before playback | `tog_ClearAllTalk` |
| 7 | Transition duration | `input_Duration` |
| 8 | Video resource key | `input_VideoResName` |

There is no base command-definition entry for `PlayVideo`. Calling the actual custom editor visualizer with `param == nil` returns seven values: `{0, firstEffect, firstEase, "default", true, true, ""}`. Thus the blank string occupies field 7 (duration) and field 8 (video resource) is missing from that default tuple, even though populated visualizers, parser, serializer, and runtime use fields 1–8. The 30 scanned video rows all have a non-nil field 8. This should be retained as a known editor mismatch rather than filled in silently during import.

The English corpus contains six resource keys, each repeated across five localized configs: `CH04ED/CH04ED`, `CH06ED/CH06ED`, `CH09ED/CH09ED`, `CH10001ED/CH10001ED`, `CH10001Intro1/CH10001Intro1`, and `CH10001Intro2/CH10001Intro2`. This is story-source evidence only; which installed bundle supplies each video and whether those assets match the source are unverified.

### Playback lifecycle

```mermaid
sequenceDiagram
    participant Story as AVG scheduler
    participant Ctrl as Avg_3_TransitionCtrl
    participant AVPro as AVProVideoGUICtrl
    participant Video as Video events
    Story->>Ctrl: PlayVideo(p1..p8)
    Ctrl->>Ctrl: reset speed, disable menus, clear talk/actors/stage, stop audio
    Ctrl->>Ctrl: raise canvas order; start close transition
    Ctrl-->>Story: return -1 (suspend)
    Ctrl->>AVPro: SetParam(video resource, fixed AVPro options)
    Ctrl->>AVPro: FadeIn
    AVPro->>Video: VIDEO_START
    Video->>Ctrl: open transition; suppress repeat clear flags
    AVPro->>Video: VIDEO_FINISHED
    Video->>Ctrl: close transition, then clear AVPro player
    Ctrl->>Ctrl: start reveal transition and timer for _GoOn
    Ctrl->>Story: AvgPanel:RUN() at video end
    Note over Story,Ctrl: next story command may run while reveal cleanup is pending
    Ctrl->>Ctrl: restore canvas order, speed, and menu buttons in _GoOn
```

The command clears voice playback and Wwise tracks, clears scene/talk/characters, resets speed, disables all menu buttons, clears gamepad selection, and raises the canvas sorting order before it starts the opening transition. Its return is always `-1`. After the transition timer, `_PlayVideoStart` registers `VIDEO_START`/`VIDEO_FINISHED`, sets the AVPro resource and fixed playback options, then fades the player in.

The `VIDEO_START` callback starts the open/reveal transition with both clear flags set false. `VIDEO_FINISHED` starts the close/cover transition. `_PlayVideoEnd` then clears AVPro, begins the reveal transition, schedules `_GoOn`, and calls the main story panel’s `RUN()` immediately. `_GoOn` later clears video transition state, restores the original canvas sorting order, resets speed, and reenables menu buttons. The probe checks the call order with a mocked AVPro controller; it does not decode or play a real video.

The controller binds its AVPro subcontroller only when its panel ID is the story player (`AvgST`). That is an editor/runtime boundary to validate when building preview support.

The main-panel scheduler advances the command cursor after the handler returns, then stops automatic progression for a negative return. During video playback, `_PlayVideoEnd` calls `AvgPanel:RUN()` from the video event path; the later `_GoOn` timer restores canvas order, speed, and menu state. This sequencing is why a renderer-neutral runtime needs an explicit suspended-video state and must represent cleanup as a separate scheduled effect.

## Editor routing and extracted structure

The inspected `Avg_3_Transition` prefab has an `AVProVideoGUI` subtree, the `----film_mode----` root with `imgUpMask` and `imgDownMask`, an `imgCurtain`, six `AvgTrans_1`…`AvgTrans_6` roots, and `goWordTrans` with left/right text nodes. See the extracted [hierarchy JSON](../assets/viewer-ui/hierarchies/avg_3_transition.hierarchy.json). It describes installed prefab structure, not a screenshot.

`AvgEditorCtrl` routes `SetFilm` and `SetTrans` through preview group C after restoring prior transition history. `NewCharIntro` has a separate group-F controller preview (documented in the [intro specification](intro-and-scene-headings.md)). `SetWordTrans` and `PlayVideo` are absent from groups A–F and neither has a named `QP_*` preview method in `AvgEditorQuickPreview`; this `OnBtnClick_Preview` path therefore has no listed dispatch for them. Other UI routes have not been ruled out. The editor quick-preview `SetQuickPreview` path only invokes a same-named `QP_` method when one exists.

Prefab form records for the four commands are in [`editor-prefab-forms.json`](../commands/editor-prefab-forms.json). They are structural observations from `/srv/StellaSora`; direct source-to-prefab version equivalence and actual widget behavior remain open.

## Proposed portable contract

These type and port names are design recommendations, not existing pinned-source classes.

```mermaid
flowchart TB
    Row[Preserved Lua command row] --> Decode[Effective schema + diagnostics]
    Decode --> Runtime[Runtime interpreter]
    Runtime --> Scheduler[Clock, wait, and video suspension]
    Runtime --> Intent[Serializable timed transition intents]
    Intent --> Presenter{Renderer adapter}
    Presenter --> Unity[Unity-style prefab/effect/AVPro]
    Presenter --> Web[React + MobX]
    Presenter --> Roblox[Roblox UI and effects]
    Decode --> Editor[Editor domain + validation]
    Editor --> Form[Replaceable editor presentation]
    Editor --> Encode[Loss-preserving Lua export]
    Encode --> Row
```

Represent film masks, curtain/effect transitions, word overlays, and video playback as separate intents. The domain should own command ordering, waits, event suspension, and clear flags. A presentation adapter should own animation sampling, mask geometry, shader/effect texture use, font/text layout, AVPro or platform video playback, and UI affordances. Keep the Lua document’s exact field count and values alongside the effective schema so that editor defaults do not rewrite missing or extra fields.

## Deterministic evidence

- [`transition-schema-audit.json`](../tests/transition-schema-audit.json) is generated by [`audit_transition_commands.py`](../../tools/audit_transition_commands.py). It evaluates 3,356 localized configs under Lupa Lua 5.5, measures the actual custom visualizer default tuple lengths, compares field indices, and counts selected story values. All configs loaded without reported failures.
- [`transition-command-results.json`](../tests/transition-command-results.json) is generated by [`check_transition_commands.py`](../../tools/check_transition_commands.py). It runs selected original `SetFilm`, `SetTrans`, `SetWordTrans`, and `PlayVideo` methods with mocked services.
- Reproduce with:

```sh
/tmp/ss-unitypy/bin/python tools/audit_transition_commands.py \
  --output research/tests/transition-schema-audit.json
/tmp/ss-unitypy/bin/python tools/check_transition_commands.py \
  --output research/tests/transition-command-results.json
```

These checks do not validate rendered transitions, actual frame timing, installed video assets, AVPro decoding, 4:3/2:1/20:9 layouts, editor widget behavior, or source/build equivalence.

## Open questions

- Which transition-effect assets and preset entries are selected in the installed game for each source key?
- What exact Unity animation frames and materials do `AvgTrans_1` through `AvgTrans_6` produce?
- What happens when the editor loads a source `SetTrans` style value 5–7 beyond its five-item option list?
- Can the editor safely preview `SetWordTrans` and `PlayVideo`, and what should the missing `PlayVideo` default p8 value be?
- Which installed media bundles contain the six `PlayVideo` source keys, and do they match the pinned story repository?
- What are the measured film-mask and transition safe areas at 4:3, 2:1, and 20:9?
- Does the installed editor's form for any out-of-range `SetTrans` style preserve the unknown numeric value, clamp it, or choose another option when saved?
