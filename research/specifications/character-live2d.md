# Character Live2D commands

Status: behavior below comes from `Lua/Game/UI/Avg/Avg_2_L2DCtrl.lua:113–275` at SRC-01 commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`; selected paths are exercised against that source with stubbed engine functions in [char-live2d-results.json](../tests/char-live2d-results.json). It is not a validated renderer or evidence that the installed build matches the pinned source. Character Live2D (`SetCharL2D`) differs from the full-scene CG command `SetL2D` and its `CtrlL2D` control.

## Inputs and scheduling

`SetCharL2D` consumes positional values `(character ID, type, emoji, animation, flag)`. It adjusts the ID through `AdjustMainRoleAvgCharId`, resets AVG speed, and uses a constant transition time `T = 0.75` seconds. The return starts at T but becomes zero when the fifth value equals numeric `0`; a type-zero update with both instance and offset also returns zero. In particular, zero return **does not cancel or shorten** a tween or deletion timer. Missing prefab or offset asset returns `-1`; see the scheduler specification before interpreting that value. Entry already instantiates and stores the object before testing whether its offset asset exists, so missing-offset handling is not an atomic rollback in this method.

Types 1, 3 and 5 replace any existing instance of the same adjusted ID, instantiate `Actor2D/CharacterAvg/{id}/{id}.prefab` under stage 1's Live2D parent, set the camera layer, play looping `idle`, ensure an emoji root and bind its canvas camera, then load `Actor2D/CharacterAvg/{id}/{id}.asset`. Other odd values index a table not defined by this method and should not silently be treated as a supported position.

The top-level instance moves along X using an unscaled-time `OutQuint` tween from the first to the second column below. The numeric values are multiplied by design width and divided by 100; they are not fractions of the whole visible screen. Types 2, 4 and 6 use the same lookup for exit, tween to the second value with `InQuint`, then schedule deletion after T. An even command with no existing instance *or* no offset data performs no instance action; its returned duration is still governed by the initial fifth-argument rule.

| Type | X from multiplier | X to multiplier | Operation |
|---|---:|---:|---|
| 1 | -0.75 | -0.25 | enter left |
| 2 | -0.25 | -0.75 | exit left |
| 3 | -0.75 | 0 | enter center |
| 4 | 0 | -0.75 | exit center |
| 5 | 0.75 | 0.25 | enter right |
| 6 | 0.25 | 0.75 | exit right |

A separate child `root` receives the offset asset's scale `s` and position `(x/100, (y - designHeight/2)/100, 0)` from `GetOffsetData(PanelId.AvgST, indexOfPose(reuseL2DPose or 'a'), true, 0, 0)`. Its return-selection logic is still unknown; raw offset fields alone do not resolve pixel positioning. Design dimensions are not necessarily physical viewport dimensions.

Type 0 requires both a current instance and offset. A nonempty animation is sent to `NovaAPIHotfix.PlayL2DAnim(transform, name, false, true)`; a nonempty emoji is passed to `_SetEmoji`. Neither changes the command's zero return. Emoji string `none` is passed but `_SetEmoji` does not create or close an emoji for it. `close` triggers `tOut` on existing child animators. Other strings replace emoji children, instantiate `UI/Avg/AnimEmoji/{emoji}.prefab`, set `tIn`, compute character/pose/emoji-dependent offset, and normally play the associated sound. Non-looping emoji schedule deactivation after five seconds; loop membership comes from the character emoji preset. Timers, animation playback and the sound engine remain to be tested in the original runtime.

## Independent implementation boundary

The story runtime needs to retain adjusted character identity, instances, requested animations and emoji, transition deadlines, and the distinct scheduler return. A platform adapter needs to resolve Unity-origin assets into a supported character representation, render Cubism deformation and textures with correct layering, perform camera/offset transforms, and reproduce animation, emoji and audio events. A React/MobX view or Roblox presentation can consume the same evaluated commands and timeline; neither should redefine story semantics. The precise cross-platform asset conversion and clock model remain open.

```mermaid
flowchart LR
  Story[Lua story row] --> Runtime[Command and scheduler]
  Runtime -->|return duration| Scheduler[Story continuation]
  Runtime -->|character actions and timed transitions| Scene[Platform-neutral scene state]
  Scene --> Adapter[Renderer and audio adapter]
  Assets[Model, clips, offsets, emoji] --> Adapter
  Adapter --> View[Presentation at target viewport]
```

## Commission fixture and installed asset evidence

Group 1 of `DP_multi01.lua` enters Amber `avg1_103` with type 1 and fifth value 0, and Iris `avg1_111` with type 5 and fifth value 1. Later it requests Iris's `avg_emoji_exclamation`, Amber's `presents_a`, and Amber's `avg_emoji_happy`. The nine-case source probe includes both entrances, animation, emoji, exit and both missing-asset branches. Its offsets, scene objects and callbacks are synthetic: it does not execute actual Cubism motion or prove game frames.

## Editor and interchange

SRC-01 `Editor/CmdInfo.lua` lines 828–855 constructs a default of `{ctrl.tbAvgCharId[3], 0, "none", "", 0}`. The third character depends on the current list. The character picker edits slot 1. The type dropdown uses the raw index. Emoji lookup subtracts one when displaying and adds one when reading. The motion field accepts free text. The serializer writes that text between quotes without an escaping step in this method. Preserve the original string, including spelling, on import and unedited export. A replacement editor can suggest a related clip as an explicit edit.

The fifth field is displayed as duration. `AvgEditorCtrl.lua` lines 1618–1640 format three decimal places and convert invalid numeric input to zero through `tonumber` and `FormatNum`. In the player this field controls continuation. The fractional test value 0.125 returns 0.75 and requests a 0.75-second tween. An absent actor receiving type 0 with flag 1 returns 0.75 without requesting a motion. Preserve the numeric token in the document and derive the wait behavior independently. The English audit found only 0 and 1 in this slot.

## Installed models and motions

[Inventory](../assets/commission-live2d/inventory.json) and [resolved assets](../assets/commission-live2d/resolved.json) record the source paths, bundle hashes, transform ancestry, clip bindings, durations and exported file hashes. Resolving `SetCharL2D` requires the unsuffixed prefab. Follow its `root/----live2d_modle----` child (spelling as serialized), match the CubismModel and L2DAnimPlayer on the same GameObject, then resolve each pointer by its owning serialized file and signed path ID. Preserve IDs as decimal strings or 64-bit integers. JavaScript Number loses precision for these values.

| Story ID | Prefab child | External owner in InstallResource | Idle | presents_a |
|---|---|---|---:|---:|
| avg1_103 | 10301_L | char_l2d_10301.unity3d | 5.983 s | 3.500 s |
| avg1_111 | 11101_L | char_l2d_11101.unity3d | 5.983 s | 3.000 s |

Both players bind ten primary clips and ten end slots pointing to idle. Unity clip lengths agree with the sibling motion3 durations within 0.00001 seconds for all slots. Row 8 selects Amber's fourth clip. Its motion3 metadata says Loop=true while the Lua request passes false. Keep the invocation's loop request separate from file metadata. The engine's actual completion, fade and idle transition remain unmeasured.

The full install scan read 12,218 UnityFS directories without errors. File ID zero binds locally even when a different bundle bears the same CAB name. Positive file IDs index the external list starting at one. When multiple owners exist, these tools select a unique sibling in the prefab directory and record the alternatives in the audit. This is an analysis convention. Runtime precedence is unknown. The [embedded model example](../assets/commission-live2d/embedded-110.json) uses a separate package for authoring JSON after matching the model bytes, clip payloads and decoded texture pixels. Such matches do not establish identical physics configuration.

[Amber offsets](../assets/commission-live2d/avg1_103-offsets.json) and [Iris offsets](../assets/commission-live2d/avg1_111-offsets.json) preserve the two serialized position sets. Stage 1 initializes an orthographic size of 9 and 2500×1800 canvas rectangle in SRC-01 `Avg_1_BgCtrl.lua` lines 96–118. That gives 100 canvas units per world unit before other transforms. The model-to-world scale, selected offset fields, stage clipping, canvas adaptation, emoji and sound still need reference checks.

## Corpus and visual checks

The [English motion audit](../tests/commission-motion-audit.json) checks 503 rows in 20 trusted localized configs, covering 43 character IDs and 83 installed prefab copies. It evaluates potential requests by row, independently of branching, instance state or group selection. Entrances request idle. Type 0 with a nonempty animation requests the literal name assuming the instance and offset exist. Other rows produce no motion request in this analysis.

- 271 requests matched every checked prefab copy. All three requests in DP_multi01 group 1 matched.
- 16 lacked an exact name in every checked copy. Twelve use `present_a` and four use `present_b`. Each checked list contains the corresponding plural form. For example, avg1_130 has `present_a` at DP_single130 row 4 and `presents_a` at DP_multi02 row 63. Whether the native player handles aliases is unknown.
- Eight requests use avg1_121 (Kaede), for whom the scan found no matching AVG bundle filename.
- 208 rows request no motion. These include emoji updates and exits.

[Amber's isolated motion](../visuals/commission-live2d/amber-presents-a.mp4) and the [reproduction procedure](../visuals/commission-live2d/README.md) test the asset path and Cubism playback. The isolated model canvas excludes game cameras, scene UI, emoji, audio, pre-roll and transitions. Full commission playback and paired captures at all three aspect ratios remain open.
