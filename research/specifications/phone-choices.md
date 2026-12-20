# Phone reply choices

This source-backed slice covers `SetPhoneMsgChoiceBegin`, `SetPhoneMsgChoiceJumpTo`, and `SetPhoneMsgChoiceEnd` at `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`. The base message and phone-window contract is in [phone-presentation.md](phone-presentation.md). The main player's general choice-target preprocessor is described in [choice-target-indexing.md](choice-target-indexing.md).

## Observed command shape

| Command | Story parameters | Runtime effect |
|---|---|---|
| `SetPhoneMsgChoiceBegin` | 1 group ID; 2–4 female choice strings; 5–7 male alternatives; 8 speaker character ID | Resolves up to three nonempty choices, appends a selectable phone row, asks for input, and returns `-1` for a new process row. Empty male strings fall back per choice to positions 2–4. An empty speaker falls back to the adjusted main-role ID. |
| `SetPhoneMsgChoiceJumpTo` | 1 group ID; 2 one-based choice index | When a saved decision matches this group and index, it passes through with `0`. A different saved index closes the previous group during history/replay handling. With a decision list present but no entry for this group, it returns `-1` after an auto-play check. |
| `SetPhoneMsgChoiceEnd` | 1 group ID | Ends the phone choice region through the phone-choice-end event and returns `0`. |

The corresponding pinned runtime methods are [`SetPhoneMsgChoiceBegin`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1223), [`SetPhoneMsgChoiceJumpTo`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1291), and [`SetPhoneMsgChoiceEnd`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1317).

`SetPhoneMsgChoiceBegin` receives internal `bWaitRefresh` and `nProcess` arguments from the controller. A duplicate process key refreshes existing history when allowed and exits before appending a second choice row. If there is no decision table at all, the jump handler returns `0`; the `-1` case applies when a decision table exists but has no entry for the current group.

[`AvgCmdDefine.SetPhoneMsgChoiceBegin`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L1640) declares four fields for `SetPhoneMsgChoiceBegin`; the [custom form and parser](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1439) and [serializer](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1467) read or write positions 1–8. Its form shows three female text inputs or three male alternatives based on player sex, plus a group ID and character control. The serializer writes eight story positions. Preserve all eight even if an editor control or schema source reports only four. The other two command descriptors match their custom parser and serializer counts.

The [`SetPhoneMsgChoiceJumpTo` editor form](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1486) reads `enable_in_visualize_preview` as a nonnumeric field on the parameter table. `AvgEditorCtrl:Proc_EnableChoicePreview` [keeps one enabled branch per group](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1288); when no branch is enabled it selects index `"1"`. The [story serializer](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1495) writes only group ID and choice index, so this field is editor preview state rather than a serialized Lua story parameter.

## Main story and phone-chat routes

```mermaid
sequenceDiagram
  participant Story as Story command rows
  participant Prep as AvgPanel preprocessing
  participant Runner as AvgPanel scheduler
  participant Phone as Avg_5_PhoneCtrl
  participant View as Phone prefab choice row
  participant Input as Player selection
  Story->>Prep: scan Begin, JumpTo and End by group
  Prep-->>Runner: group to target-row map
  Runner->>Phone: SetPhoneMsgChoiceBegin(params)
  Phone->>View: append text or image choice row
  Phone-->>Runner: -1, wait for selection
  Input->>Phone: choose index
  Phone->>Runner: SetPhoneMsgChoiceJumpTo(group, index)
  Runner->>Story: resume at indexed branch target
  Story->>Phone: SetPhoneMsgChoiceEnd(group)
```

In the main AVG story path, [`AvgPanel` preprocesses](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L401) a separate `tbPhoneMsgChoiceTarget` map and [sets the execution cursor](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L871) to the selected target. The target map uses group IDs as supplied during indexing; `SetPhoneMsgChoiceJumpTo` stringifies the choice index at lookup. `SetPhoneMsgChoiceEnd` stringifies its group ID at lookup. Keep these coercions in the domain layer. [The existing target-index tool](../../tools/choice_targets.py) already records the phone family alongside ordinary, major and personality choices.

The same phone controller methods also serve address-book chat. [`PhoneChatCtrl`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Phone/Chat/PhoneChatCtrl.lua#L374) handles selection events with `PlayerData.Phone`, advances its chat process cursor, and records selection history. This route does not call the main `AvgPanel` story cursor. The portable model should expose the selected group/index as a domain event and let the host runtime decide whether it advances an AVG story row or a phone-chat process.

## Choice row presentation

The [runtime refresh method](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L766) activates text and image option groups with at most three option buttons. Text options use processed strings and calculate a dynamic row height. Image options load `pic_` entries from `Icon/AvgPhoneImageMsg/`; other non-text choices load `Icon/AvgPhoneEmojiMsg/`. The source sizes emoji cells to 200×200 and computes picture-cell geometry from the loaded sprite dimensions. Preserve those source formulas for later reference-frame checking.

The runtime [classifies the whole choice row from the first resolved option](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1248): ordinary text selects `ReplyMsg`, `pic_` selects `ReplyImgMsg`, and `emoji_` reads `AllEnum.PhoneMsgType.ReplyEmoji`. The pinned [enum table](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/GameCore/Common/AllEnum.lua#L1528) has no `ReplyEmoji` member. In this Lua state that lookup is nil. The [choice view](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L774) still takes its non-text branch for a nil type and chooses the emoji asset path, while its gamepad navigation check for `ReplyEmoji` cannot match. This optional branch is not reached by the 3,905 choice items in the scanned corpus: none begins with `emoji_` or `pic_` under either sex-specific resolution path, so each row classifies as text. The mismatch is pinned source behavior and synthetic-probe output, not an observed installed-game result.

The [editor quick-preview code](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgEditorQuickPreview.lua#L662) always activates the text option group and lays out the female/male text fields. It does not use the runtime's image/emoji path. Image choice preview therefore needs a separate editor contract and reference check. No actual game or editor capture has been compared for this screen.

When a choice is clicked, [`OnBtnClick_ChoiceMsg`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L238) removes the active choice row, records a per-contact group/index decision, plays `ui_choice_click`, and emits a selection event. Text choices also create a phone choice log entry. During story replay, [`GetNextDataState`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L948) compares stored decisions with each jump marker; a mismatched prior branch marks the choice region active until its end marker. Choice history and branch position must therefore be state separate from the visual option buttons.

## Example source fixture

The English phone-chat file [`PM15601.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/PM15601.lua#L34) begins a two-option Nazuna reply group with two `SetPhoneMsgChoiceJumpTo` branches and a matching `SetPhoneMsgChoiceEnd`. Its choice payload uses six sex-specific option-string slots and `avg3_100` as the speaker. The reusable [choice-target pipeline output](../stories/phone-choice-fixture-targets.json) maps group `"1"` to branch ordinals 157 and 160, end ordinal 163, and first `End` ordinal 184. This is an existing story fixture for the command pipeline, not one of the requested Fleeting Glimmers or commission scenes.

## Reproducible checks and boundaries

[`phone-schema-audit.json`](../tests/phone-schema-audit.json) scans all 3,356 localized config files. It reports 1,826 begin rows, 3,912 jump rows and 1,812 end rows, with zero config load failures. Counts include localized and repeated story rows. Its source-method scan expands loop-indexed fields such as the six choice text slots. It records the missing `ReplyEmoji` member and classifies resolved choice payload prefixes.

[`phone-command-results.json`](../tests/phone-command-results.json) executes selected original phone methods with mocked timers, UI, assets and events. It checks gender fallback, text/image/emoji classification, duplicate-process suppression, row heights, and same/different/unrecorded branch decisions. It does not run Unity or establish actual rendering, gamepad input, phone-chat persistence, scheduler timing, or installed-build equivalence.

```sh
/tmp/ss-unitypy/bin/python tools/audit_phone_schema.py --output research/tests/phone-schema-audit.json
/tmp/ss-unitypy/bin/python tools/check_phone_commands.py --output research/tests/phone-command-results.json
```
