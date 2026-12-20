<details>
<summary>Clanker comment using OpenAI</summary>

# `SetMainRoleTalk`: main-character portrait and head control

This contract describes the pinned `MakoStar/ss-lua` source at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](../sources.md#source-registry). It does not establish that the installed game files use the same implementation. The source declaration, command editor and runtime disagree about the row schema, so retain their observations separately until a real story load/edit/save comparison resolves the discrepancy.

## Observed source contract

| Source | Observed behavior | Pinned locator |
|---|---|---|
| Main dispatch | `AvgPanel` binds the command to `Avg_4_TalkCtrl:SetMainRoleTalk`. | [`AvgPanel.lua:170`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L170) |
| Base declaration | Talk category, `preview = true`, allowed in ST/BT/CG/GD, eight descriptors. The declared fields are animation type, mask, pose dropdown, face, emoji, shake, duration (default 1), and wait (default true). | [`AvgCmdDefine.lua:1436–1504`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L1436-L1504) |
| Animation options | `MainRoleHead` indexes are 0 `在场`, 1 `淡入`, 2 `跃入`, 3 `淡出`, 4 `跃出`. `Mask` exposes off/on at indices 0/1. | [`AvgCmdParamOptionDefine.lua:168–174`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L168-L174), [`AvgCmdParamOptionDefine.lua:92`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L92) |
| Runtime reads | Reads nine positions: animation, mask, face, emoji, shake, body pose, requested duration, wait flag and actor ID. A nil actor ID becomes `avg3_100`. | [`Avg_4_TalkCtrl.lua:1311–1323`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1311-L1323) |
| Editor parser and serializer | Parser and visualizer address positions 1–9. Serializer emits all nine. Entering an exit animation (new type ≥3) from a type <3 clears the face field. The nil visualizer default is `{0,0,"002","none","none","z",0,false,"avg3_100"}`. | [`CmdInfo.lua:984–1028`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L984-L1028) |
| Editor grouping and preview | The command is in the talk-colored command list and talk preview group D. The preview handler restores controller state and directly calls the selected Talk controller method with temporary values. | [`AvgEditorCtrl.lua:486–498`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L486-L498), [`AvgEditorCtrl.lua:545–549`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L545-L549), [`AvgEditorCtrl.lua:1538–1573`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1538-L1573) |
| Extracted editor form | Local installed `AvgEditorUI` has both command-config and full-parameter grids with dropdowns for animation, mask, body, emoji and shake; inputs for actor ID, face and duration; and a wait toggle. This is a structural export, not a screenshot or proof that the installed prefab matches the pinned source. | [`editor-prefab-forms.json`](../commands/editor-prefab-forms.json), [`sources.md`](../sources.md#source-registry) |

## Parameter disagreement

| Position | Base declaration | Editor and runtime | Notes |
|---:|---|---|---|
| 1 | MainRoleHead index | MainRoleHead index | 0–4; see animation table below. |
| 2 | Mask index | Mask index | 0 hides the mask; 1 targets alpha 0.5. |
| 3 | String pose dropdown (`CharPose_1` hint), default empty | Face string; editor nil default `"002"` | 40,401 corpus rows have nil here; all other observed values are strings. |
| 4 | String input labeled face, default `"002"` | Emoji resource name; editor nil default `"none"` | The corpus contains emoji names plus `close` and `none`. |
| 5 | Emoji dropdown, default empty | Shake type; editor nil default `"none"` | Runtime forwards this to the character shake event. |
| 6 | Shake dropdown, default empty | Body pose; editor nil default `"z"` | Corpus values include `z` and `v`; the runtime calls this `sBody`. |
| 7 | Duration number, default 1 | Requested scheduler duration; editor nil default 0 | Returned only when wait is true and duration > 0. |
| 8 | Wait boolean, default true | Wait boolean; editor nil default false | Corpus values are literal booleans. |
| 9 | Not declared | Actor ID; editor nil default `avg3_100` | Runtime applies the same fallback when nil. |

This is a source-level mismatch, not a proposed migration rule. A compatible document layer should preserve the original nine-value row, distinguish absent/nil from explicit defaults, and surface which source schema is being applied. Do not regenerate existing rows from the eight-field declaration.

## Runtime behavior

The talk controller starts the head animation, adjusts the thinking mask, sends an avatar operation, and requests emoji and shake operations. Animation type 0 sends a portrait switch; types 1 and 2 send portrait set; types 3 and 4 send reset. The character controller maps those events to portrait setup/switch/exit, emoji and shake handlers. Reset only invokes its exit routine for `avg3_100`, `avg3_101`, or `avg4_999`, then clears its current main-role ID. The event receivers have not been executed by the focused probe.

| Type | Head request | Ease | Character event |
|---:|---|---|---|
| 0 | No head entrance/exit tween | — | Switch portrait immediately |
| 1 | Alpha 0→1 at y = −78 | OutSine | Set portrait |
| 2 | y = −178→−78, alpha stays 1 | OutBack | Set portrait |
| 3 | Alpha 1→0 at y = −78 | InSine | Reset/exit request |
| 4 | y = −78→−178, alpha stays 1 | InBack | Reset/exit request |

The animation table comes from [`_PlayHeadInOutAnim`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L685-L735), using durations initialized at [`Avg_4_TalkCtrl.lua:297–298`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L297-L298). The mask and scheduler rules follow the command method at [`Avg_4_TalkCtrl.lua:1324–1349`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1324-L1349). For types 1–4, head tweens use the controller's fixed 0.5-second duration and unscaled update. They kill prior head/position tweens and set the starting alpha and y position before requesting new motion. Type 0 returns before those actions. The mask target is alpha 0 for index 0 and 0.5 otherwise; a fade is requested only when the current alpha differs. That fade uses fixed 0.25-second unscaled time. When type 3 needs a mask fade, it is delayed by `0.5 - 0.35 = 0.15` seconds. The duration and wait fields only determine the command's scheduler return: return the requested duration when wait is true and duration >0, otherwise return 0. Thus scheduler waiting is separate from these fixed visual timings.

The controller always emits the emoji event with `bPlaySound=true` and the shake event, including for animation types 3 and 4. The character-controller receivers [`Avg_2_CharCtrl.lua:470–536`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L470-L536) route these to portrait setup/switch/exit, emoji and shake methods. The shown handlers send identifiers and requests; they do not establish final pixels, emoji timing, shake animation, or asset loading behavior.

```mermaid
sequenceDiagram
    participant S as Story scheduler
    participant T as Talk controller
    participant A as Avatar controller
    participant V as Unity-facing effect handlers
    S->>T: SetMainRoleTalk (9 positional fields)
    T->>T: Request head and mask animation
    alt type 0
        T->>A: Switch portrait (actor, pose, face)
    else types 1 or 2
        T->>A: Set portrait (head root, actor, pose, face)
    else types 3 or 4
        T->>A: Reset/exit actor over fixed 0.5 s
    end
    T->>A: Set emoji (actor, emoji, playSound=true)
    T->>A: Shake (actor, shakeType)
    A->>V: Apply portrait, emoji, shake and exit effects
    T-->>S: duration if wait and duration > 0; otherwise 0
```

## Corpus evidence and source probe

[`set-main-role-talk-row-audit.json`](../tests/set-main-role-talk-row-audit.json) scans the pinned `_*/Config/*.lua` corpus without executing story code. It parsed 3,356/3,356 files with no failures and found 112,229 literal `SetMainRoleTalk` rows. Every row has a table with nine positional literal values and no keyed fields. Position 9 is `avg3_100` in 111,920 rows and `avg4_999` in 309. Positions 1–2 contain only the declared option indices. Position 7 is `0.0` in 111,313 rows; position 8 is false in 111,699. Full raw-token frequencies for positions 1–9 are preserved in the audit artifact. Counts include repeated stories and localizations; they are not unique story counts.

`tools/check_main_role_talk.py` loads the pinned declaration/options and executes the original Talk controller and CmdInfo methods through Lupa with mocked event, tween, UI and editor services. [`main-role-talk-command-results.json`](../tests/main-role-talk-command-results.json) records seven checks: all five animation paths, return timing, selected emitted event fields, the type-3 delay, parser field order/face clearing, nine-field editor defaults and serialization. The probe does not execute `Avg_2_CharCtrl` event receivers, Unity assets or animations, clocks, rendered frames, or the installed build.

Reproduce both artifacts:

```sh
/tmp/ss-unitypy/bin/python tools/audit_story_command_rows.py \
  --command SetMainRoleTalk \
  --value-position 1 --value-position 2 --value-position 3 \
  --value-position 4 --value-position 5 --value-position 6 \
  --value-position 7 --value-position 8 --value-position 9 \
  --max-distinct-values 128 \
  --output research/tests/set-main-role-talk-row-audit.json
/tmp/ss-unitypy/bin/python tools/check_main_role_talk.py \
  --output research/tests/main-role-talk-command-results.json
```

For a user-supplied story file, the same scanner accepts repeated `--story PATH` options together with `--command SetMainRoleTalk`. It still performs a syntax-only read and only counts literal command rows and parameter fields supported by `story_document.py`; it does not run story code.

## Portable behavior and editor boundary

The source behavior can be represented as a command operation over an actor identifier, portrait pose/face, head entrance/exit mode, optional emoji/shake, mask target, and an independently requested scheduler wait. Store actor portrait state and time-based visual requests in the domain model; let the presenter decide how to draw the head, mask, emoji and motion. The domain should own whether a command blocks story progression, not a React component, Unity tween or Roblox animation object.

The editor can expose nine logical fields with a versioned schema and diagnostics. Its view model can map those fields to any UI, while parser/export operations retain the original row and explicit nil positions. A different UI must not silently adopt the eight-field base declaration or reorder the runtime slots. Preview should call the same domain operation as playback against an isolated state snapshot; the pinned editor directly restores controller history and invokes the controller method, so isolation is a proposal rather than observed source behavior.

## Open questions

- Which source version is used by the installed build, and does its command loader accept the nine-field rows found in the pinned repository?
- Does editor save retain p9 and nil p3 values for representative original rows, including both actor IDs?
- What are the complete pose, emoji and shake option registries, validation rules and asset mappings?
- How do the fixed requests appear at 4:3, the authored 2:1 Talk prefab reference, and 20:9, and what does the game show at matched timestamps?
- What happens for out-of-range animation/mask indices, malformed values, unknown actor IDs, or errors in event receivers?

No 1:1 fidelity claim follows from this source analysis or the structural prefab export.

</details>
