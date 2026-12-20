# Intro cards, scene headings, and character reveals

This specification covers `SetIntro`, `SetSceneHeading`, and `NewCharIntro` in `MakoStar/ss-lua` at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](https://github.com/MakoStar/ss-lua/tree/3992508e999f96ea1bde3585d6a1c232d03a3d15). It records what that source does and proposes a portable contract for an independent player/editor. The extracted Unity hierarchy and sprite sheets come from `/srv/StellaSora`; source/build equivalence is not established.

## What the player presents

The three commands use the `Avg_6_MenuCtrl` controller but represent different kinds of presentation:

| Command | Story data | User-facing behavior | Handler return |
|---|---|---|---|
| `SetSceneHeading` | Five text strings: time, month label, date label, main place, secondary place | Opens the time-and-place overlay, writes its five text nodes, plays `time_in`, then hides the overlay | `nTimeHeadingDuration` (default `0`); hide timer fires 0.5 seconds later |
| `SetIntro` | Icon key, episode/title text, name text, synopsis text, and an effective fifth integer flag | Stores the first intro row for the current story ID. Normal playback does not open it at this row. The skip path can show a modal before finishing the story. | `0` |
| `NewCharIntro` | Character key, display name, title, body/pose key, face key, X, Y, scale, animation index | Assembles a portrait behind a camera, shows a name/title card, plays a selected animation and sound, then hides it | Animation clip duration minus `0.2` seconds; hide timer uses the full clip duration |

The commands’ source contracts are intentionally kept separate from the screenshot/layout contract. Exact positions, text wrapping, and crop behavior still require original-game captures at 4:3, 2:1, and 20:9.

## `SetSceneHeading`

### Parameters and editor fields

| Index | Meaning in source | Editor control |
|---:|---|---|
| 1 | Time | `inputTime` |
| 2 | Month label | `inputMonth` |
| 3 | Day/date label | `inputDay` |
| 4 | Main location | `inputPosMain` |
| 5 | Secondary location | `inputPosSub` |

`AvgCmdDefine.lua` declares five string fields, and the editor visualizer, parser, and serializer each handle indices 1–5. The serializer applies `Avg_ProcEnquotes` to every value. No discrepancy was found in the inspected source path.

### Runtime order and timing

```mermaid
sequenceDiagram
    participant Scheduler as AVG scheduler
    participant Menu as Avg_6_MenuCtrl
    participant View as Heading view
    Scheduler->>Menu: SetSceneHeading(p1..p5)
    Menu->>Menu: bALL = false; reset action buttons
    Menu->>View: assign time, month, date, main place, sub-place
    Menu->>View: activate overlay; play time_in
    Menu-->>Scheduler: return nTimeHeadingDuration
    Menu->>Menu: arm hide timer for duration + 0.5
    Note over Scheduler,Menu: scheduler may advance before the extra 0.5-second hide delay
    Menu->>View: hide overlay
    Menu->>Menu: bALL = true; reset action buttons
```

The duration is initialized from `GetAnimClipLength(aniTime, {"time_in", "time_out"}) - 0.3`, clamped to zero. This command’s controller method returns that value, while its own hide timer is `duration + 0.5`. The injected editor parameter animation duration and the game’s real animation timing have not been compared.

### Source example

`STm08_19_b.lua` (“The End”) supplies `"??:??", "? Month", "?th", "????", "White Room"` at source lines 314–322. That source example confirms field order, not the final rendered typography or placement.

## `SetIntro`

### Effective fields and declaration mismatch

| Index | Meaning in custom editor/runtime path | Editor control |
|---:|---|---|
| 1 | Intro icon resource key | `input_Icon` |
| 2 | Episode/title text | `title_name/input_Title` |
| 3 | Intro name/subtitle text | `title_name/input_Name` |
| 4 | Synopsis/ruby-capable text | `input_Content` |
| 5 | `1` selects bad-ending skip guidance; otherwise standard skip guidance | `dd_BE` |

The base `AvgCmdDefine.lua` entry declares four parameter descriptors. The custom `CmdInfo` visualizer/parser/serializer and delayed display method all use five. The serializer defaults a missing fifth field to `0`. The corpus audit executed all 3,356 `_*/Config/*.lua` files: 2,682 `SetIntro` rows, of which 2,680 have a non-nil fifth field (`0`: 2,619; `1`: 61). The two missing values remain distinguishable only through the original source if exact syntax must be preserved.

This mismatch matters to import/edit/export: an editor built solely from the base declaration would drop an existing field. The portable schema must model the effective fifth field and retain the declared four-field source record as evidence.

The editor control stores parameter 1 as an icon resource key, but the player’s `_DOSetIntro` assigns no image from it; it only copies the value into an unused local. `QP_SetIntro` also does not read parameter 1. The extracted modal has an `imgTitleIcon` node, so the source-to-icon binding is unresolved; do not assume the selected icon is visibly applied.

### Player flow

```mermaid
sequenceDiagram
    participant Script as Story command
    participant Menu as Avg_6_MenuCtrl
    participant Skip as AvgPanel skip path
    participant Modal as Intro modal
    Script->>Menu: SetIntro(p1..p5)
    Menu->>Menu: if story ID has no intro, store this row
    Menu-->>Script: return 0
    Note over Script,Menu: this command does not immediately display the intro
    Skip->>Skip: scan ahead for bad-ending check, SetIntro, and major choice/video boundary
    Skip->>Menu: AvgSkipCheckIntro
    alt player has stored intro
        Menu->>Modal: process text, choose skip hint, activate modal
        Menu->>Menu: pause tweens and temporarily block input
        alt confirm skip
            Modal->>Skip: AvgSkip
        else close and continue
            Modal->>Skip: AvgTryResume
        end
    else no stored intro
        Menu->>Skip: AvgSkip
    end
```

`SetIntro` stores only the first row under `mapIntroData[sAvgId]`. The player’s `OnEvent_AvgSkipCheckIntro` returns immediately in the editor. In the player, it displays stored data, pauses tweens, blocks input, emits the pause event, sets the window alpha to zero, activates the intro root, and schedules the gamepad/window entrance after 0.1 seconds. Confirm triggers `AvgSkip`; close triggers `AvgTryResume`, blocks input for 0.3 seconds, and closes the modal. These are separate affordances: confirm follows the skip path, while close resumes.

`_DOSetIntro` processes the synopsis with the current language index and selects `SkipBETips` only when `p5 == 1`; all other values use `SkipTips`. `AvgEditorQuickPreview:QP_SetIntro` also displays the title, name, content, and matching hint directly. It does not use the player’s deferred skip path.

### Source example

The first command in `STm08_19_b.lua` is `SetIntro("ep_mainline_001", "The End", "Mom", synopsis, 1)`. It is the requested chapter 8 story fixture and exercises the bad-ending hint selection in source. The user-facing appearance still needs game-frame validation.

## `NewCharIntro`

### Parameters and editor fields

| Index | Meaning | Editor control / source option |
|---:|---|---|
| 1 | Character/portrait key | `input_AvgCharId`, resource family `AvgCharacter` |
| 2 | Display name | `name_title/input_Name` |
| 3 | Display title | `name_title/input_Title` |
| 4 | Body/pose key | `body_face/dd_Body`, `CharPose_0` |
| 5 | Face key | `body_face/input_Face` |
| 6 | Horizontal offset | `custom_data/input_PosX` |
| 7 | Vertical offset | `custom_data/input_PosY` |
| 8 | Uniform scale | `custom_data/input_Scale` |
| 9 | New-character animation index | `custom_data/dd_Anim`, `NewCharAnim` values `0`, `1`, `2` |

All nine parameters appear in the declaration, parser, visualizer, and serializer. The runtime substitutes `0`, `0`, and `1` for missing X, Y, and scale values. Other fields are passed to resource lookup or animation-name construction without a corresponding fallback in this method.

### Presentation construction

```mermaid
flowchart LR
    Cmd[NewCharIntro command] --> Reuse[Resolve character reuse resource]
    Reuse --> Portrait[Resolve body, face, offsets, scale]
    Portrait --> Sprites[Set body and face sprites]
    Sprites --> Transform[Apply portrait offset and X/Y/scale]
    Transform --> Camera[Camera renders portrait to square texture]
    Camera --> Card[Raw image + name/title UI]
    Card --> Animation[animNewCharIntro_<index>]
    Animation --> Timer[Hide after full clip]
    Animation --> Return[Return clip duration - 0.2]
    Card --> Sound[ui_avg_charInfo]
```

The runtime enables the offscreen camera, resolves a reusable character resource through `_panel:GetAvgCharReuseRes`, obtains body/face sprites and portrait offsets through `GetAvgPortrait`, and writes the portrait into a lazily created square render texture of `floor(2048 * RENDERTEXTURE_SIZE_FACTOR)` pixels per side. It sets the presentation animation to `animNewCharIntro_` plus parameter 9, plays `ui_avg_charInfo`, blocks input for the clip duration, and schedules camera shutdown at the full duration. It returns `duration - 0.2` to the scheduler. The probe verifies these source calls with synthetic sprite/clip data; it does not validate Unity compositing or animation frames.

The inspected editor prefab hierarchy contains `Avg_6_Menu/----NewCharIntro----/animChar/fixed_offset/char_x_y_s/rawImgChar`, a separate `offscreen_renderer/Camera/body/face` branch, and `animUI/tmpRoleName` plus `tmpRoleTitle`. This hierarchy is an installed-build structural observation, not a rendered screenshot. A matching `QP_NewCharIntro` method was not found by name in the pinned quick-preview source, but `AvgEditorCtrl` includes `NewCharIntro` in preview group F and dispatches the command to the menu controller through its standard command-preview path.

The English story `STm08_17_a.lua` provides a concrete example: character `avg3_181`, name `Narida`, title `White Cat Troupe, First Squad Captain`, body `a`, face `002`, nil X/Y/scale, animation index `0`.

## Extracted visual ingredients

These are installed-build sprite sheets, not screenshots or assembled command output. The source/build version relationship is unknown.

![Extracted intro-card UI sprite candidates; not a game screenshot](../visuals/viewer-ui-assets/page-003.png)

![Extracted time-heading UI sprite candidates; not a game screenshot](../visuals/viewer-ui-assets/page-004.png)

Prefab paths and sprite candidates are listed in [the viewer UI evidence](../assets/viewer-ui-research.md) and [sprite dependency manifest](../assets/viewer-ui/sprites-manifest.json). Exact image/text overlap, clipping, motion, gradients, and all viewport adaptations remain unverified.

## Proposed portable domain and ports

The names below are a design proposal. They are not claims that the pinned code already has these objects.

```mermaid
flowchart TB
    Lua[Lua source + preserved spans] --> Doc[Story document]
    Doc --> Schema[Resolved command schema]
    Schema --> IR[IntroCard / SceneHeading / CharacterReveal values]
    IR --> Runtime[Runtime interpreter + scheduler]
    Runtime --> Effects[Timed presentation intents]
    Effects --> Ports{Presentation ports}
    Ports --> Game[Unity-style renderer]
    Ports --> Web[React + MobX renderer]
    Ports --> Roblox[Roblox renderer]
    Schema --> EditorDomain[Editor document operations + validation]
    EditorDomain --> EditorPorts{Editor presentation port}
    EditorPorts --> EditorA[UI option A]
    EditorPorts --> EditorB[UI option B]
    EditorDomain --> Doc
    EditorDomain --> Preview[Isolated preview session]
    Preview --> Runtime
```

Recommended domain values:

- `SceneHeading(time, month, day, mainLocation, secondaryLocation)` stores the five source strings. The runtime emits `ShowSceneHeading` and `HideSceneHeading` intents with source-derived timing.
- `IntroCard(iconKey, title, name, content, skipHintKind)` stores the effective fifth field as an explicit enum/value while preserving original spelling and missing-vs-zero state in the document layer. The runtime cache is keyed by story ID; a skip input may request `ShowIntroCard`.
- `CharacterReveal(characterKey, name, title, bodyKey, faceKey, x, y, scale, animationIndex)` resolves resource and portrait metadata outside the UI. The runtime emits a timed reveal request and a sound request. A renderer owns sprite composition, camera/texture implementation, layout, and animation playback.

The command interpreter should own when these effects start, what pauses, and when the script can continue. A renderer should receive serializable values and timed requests, then render them in Unity, React, Roblox, or another UI layer. The editor should edit the same document through command schema operations, not manipulate a renderer’s private widgets. Preview can use the same runtime contracts in an isolated session.

## Deterministic evidence

- [`intro-schema-audit.json`](../tests/intro-schema-audit.json) was generated by [`audit_intro_commands.py`](../../tools/audit_intro_commands.py). It evaluates 3,356 files in the pinned `_*/Config/*.lua` glob under Lupa Lua 5.5, records source hashes, compares declaration/editor/runtime field indices, and counts non-nil values. All files loaded without reported failures.
- [`intro-command-results.json`](../tests/intro-command-results.json) was generated by [`check_intro_commands.py`](../../tools/check_intro_commands.py). It executes selected original methods with stubbed UI nodes, timers, events, text processing, animation lengths, audio, assets, and gamepad APIs.
- Reproduce with:

```sh
/tmp/ss-unitypy/bin/python tools/audit_intro_commands.py \
  --output research/tests/intro-schema-audit.json
/tmp/ss-unitypy/bin/python tools/check_intro_commands.py \
  --output research/tests/intro-command-results.json
```

These probes verify selected source logic only. They do not validate Unity frame composition, running-game timing, device layouts, installed-build equivalence, or Lua editor save/load behavior. Corpus counts include localization variants and repeated stories.

## Open questions

- What does the `dd_BE` UI show for values 0 and 1 in every localization, and is another value accepted or displayed?
- Where, if anywhere, is the stored `SetIntro` icon resource applied to the `imgTitleIcon` node?
- Does any generic editor preview path render `SetSceneHeading` despite no same-named `QP_*` method or entry in the editor command-preview groups?
- Which animation clips correspond to NewCharAnim values 0, 1, and 2, and how does each frame compare with the installed game?
- Which anchors, masks, font assets, and safe areas control these overlays at 4:3, 2:1, and 20:9?
- Does the installed player consume the same five `SetIntro` fields and `NewCharIntro` timings as the pinned repository source?
- How should a cross-platform authoring UI expose the effective fifth `SetIntro` value while retaining four-field records and exact source bytes?
