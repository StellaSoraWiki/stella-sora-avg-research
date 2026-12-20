# Command behavior coverage and remaining work

Generated from [`implementation-index.json`](implementation-index.json) at source commit `3992508e999f96ea1bde3585d6a1c232d03a3d15` and [`coverage-map.json`](coverage-map.json).

The map joins all 72 catalogued command names. 72 names point to related subsystem research, and 72 have a family-level selected probe. Every row still needs a complete command contract covering parameters, defaults, validation, state changes, progression or input gates, asset needs, editor fields, and command-specific checks.

Family-level links do not imply that every command in that family is fully documented or exercised by every listed probe. `Editor forms` reports extracted prefab matches and does not prove the controls work or match the pinned source version.

## Family checklist

### Scheduler and story control flow

Related research: [execution-scheduler](../specifications/execution-scheduler.md), [linear-replay](../specifications/linear-replay.md), [group-selection](../specifications/group-selection.md), [clear-commands](../specifications/clear-commands.md), [end-command](../specifications/end-command.md).

Selected family probes: [scheduler-results](../tests/scheduler-results.json), [linear-trace-results](../tests/linear-trace-results.json), [group-spec-results](../tests/group-spec-results.json), [clear-command-results](../tests/clear-command-results.json), [clear-row-audit](../tests/clear-row-audit.json), [end-command-results](../tests/end-command-results.json), [end-row-audit](../tests/end-row-audit.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `BadEnding_Check` | [AvgPanel:BadEnding_Check](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1226) | 2 | 0 | 1 | Open |
| `BadEnding_Mark` | [AvgPanel:BadEnding_Mark](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1243) | 2 | 0 | 1 | Open |
| `CheckBE` | [AvgPanel:CheckBE](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1004) | 5 | 0 | 1 | Open |
| `CheckBECase` | [AvgPanel:CheckBECase](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1026) | 20 | 0 | 1 | Open |
| `CheckBEEnd` | [AvgPanel:CheckBEEnd](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1035) | 5 | 0 | 1 | Open |
| `Clear` | [AvgPanel:Clear](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1169) | 10227 | 1 | 1 | Open |
| `ClearStage` | [AvgPanel:ClearStage](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1187) | 0 | 0 | 0 | Open |
| `End` | [AvgPanel:End](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L782) | 3366 | 1 | 1 | Open |
| `EndIf` | [AvgPanel:EndIf](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L969) | 5 | 0 | 1 | Open |
| `IfTrue` | [AvgPanel:IfTrue](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L926) | 5 | 0 | 1 | Open |
| `IfUnlock` | [AvgPanel:IfUnlock](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L973) | 95 | 0 | 1 | Open |
| `IfUnlockElse` | [AvgPanel:IfUnlockElse](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L989) | 80 | 0 | 1 | Open |
| `IfUnlockEnd` | [AvgPanel:IfUnlockEnd](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1000) | 85 | 0 | 1 | Open |
| `JUMP_AVG_ID` | [AvgPanel:JUMP_AVG_ID](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1247) | 92 | 0 | 1 | Open |
| `Jump` | [AvgPanel:Jump](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L818) | 35 | 0 | 1 | Open |
| `SetGroupId` | [AvgPanel:SetGroupId](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L838) | 4525 | 0 | 1 | Open |
| `Wait` | [AvgPanel:Wait](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L824) | 410635 | 60 | 1 | Open |

### Stage, backgrounds, and scene effects

Related research: [background-controls](../specifications/background-controls.md), [background-assets](../specifications/background-assets.md), [stage-layout](../specifications/stage-layout.md).

Selected family probes: [background-control-results](../tests/background-control-results.json), [stage-size-results](../tests/stage-size-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `CtrlBg` | [Avg_0_Stage:CtrlBg](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L458) | 71749 | 33 | 2 | Open |
| `CtrlStage` | [Avg_0_Stage:CtrlStage](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L684) | 97432 | 10 | 2 | Open |
| `SetBg` | [Avg_0_Stage:SetBg](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L450) | 60997 | 15 | 2 | Open |
| `SetFx` | [Avg_0_Stage:SetFx](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L462) | 33036 | 4 | 2 | Open |
| `SetFrontObj` | [Avg_0_Stage:SetFrontObj](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L466) | 9239 | 0 | 2 | Open |
| `SetHeartBeat` | [Avg_0_Stage:SetHeartBeat](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L524) | 633 | 0 | 1 | Open |
| `SetPP` | [Avg_0_Stage:SetPP](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L571) | 44 | 0 | 1 | Open |
| `SetPPGlobal` | [Avg_0_Stage:SetPPGlobal](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L576) | 170 | 0 | 1 | Open |
| `SetStage` | [Avg_0_Stage:SetStage](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L596) | 13070 | 6 | 2 | Open |

### Character portraits and Live2D

Related research: [character-portraits](../specifications/character-portraits.md), [character-live2d](../specifications/character-live2d.md).

Selected family probes: [character-position-results](../tests/character-position-results.json), [portrait-switch-results](../tests/portrait-switch-results.json), [char-live2d-results](../tests/char-live2d-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `CtrlChar` | [Avg_2_CharCtrl:CtrlChar](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L963) | 396709 | 28 | 2 | Open |
| `CtrlCharHead` | [Avg_2_CharCtrl:CtrlCharHead](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L1200) | 516 | 8 | 2 | Open |
| `CtrlL2D` | [Avg_2_L2DCtrl:CtrlL2D](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_L2DCtrl.lua#L74) | 1460 | 0 | 1 | Open |
| `PlayCharAnim` | [Avg_2_CharCtrl:PlayCharAnim](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L1039) | 840 | 0 | 2 | Open |
| `PlayGradient2Anim` | [Avg_2_CharCtrl:PlayGradient2Anim](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L1065) | 575 | 0 | 2 | Open |
| `SetChar` | [Avg_2_CharCtrl:SetChar](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L815) | 83665 | 3 | 2 | Open |
| `SetCharHead` | [Avg_2_CharCtrl:SetCharHead](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L1140) | 15789 | 5 | 2 | Open |
| `SetCharL2D` | [Avg_2_L2DCtrl:SetCharL2D](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_L2DCtrl.lua#L165) | 2514 | 0 | 1 | Open |
| `SetL2D` | [Avg_2_L2DCtrl:SetL2D](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_L2DCtrl.lua#L34) | 430 | 0 | 1 | Open |

### Dialogue and talk presentation

Related research: [dialogue-text](../specifications/dialogue-text.md), [dialogue-page-progression](../specifications/dialogue-page-progression.md), [set-go-on](../specifications/set-go-on.md), [set-main-role-talk](../specifications/set-main-role-talk.md), [talk-presentation-modes](../specifications/talk-presentation-modes.md), [execution-scheduler](../specifications/execution-scheduler.md), [camera-aperture](../specifications/camera-aperture.md), [set-talk-shake](../specifications/set-talk-shake.md), [set-talk](../specifications/set-talk.md).

Selected family probes: [dialogue-fallback-results](../tests/dialogue-fallback-results.json), [dialogue-pages-results](../tests/dialogue-pages-results.json), [dialogue-progression-results](../tests/dialogue-progression-results.json), [set-go-on-row-audit](../tests/set-go-on-row-audit.json), [set-main-role-talk-row-audit](../tests/set-main-role-talk-row-audit.json), [main-role-talk-command-results](../tests/main-role-talk-command-results.json), [linear-trace-results](../tests/linear-trace-results.json), [camera-aperture-schema-audit](../tests/camera-aperture-schema-audit.json), [camera-aperture-command-results](../tests/camera-aperture-command-results.json), [set-talk-shake-row-audit](../tests/set-talk-shake-row-audit.json), [set-talk-shake-command-results](../tests/set-talk-shake-command-results.json), [set-talk-row-audit](../tests/set-talk-row-audit.json), [set-talk-command-results](../tests/set-talk-command-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `SetCameraAperture` | [Avg_4_TalkCtrl:SetCameraAperture](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1352) | 180 | 0 | 1 | Open |
| `SetGoOn` | [Avg_4_TalkCtrl:SetGoOn](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1302) | 72929 | 5 | 1 | Open |
| `SetMainRoleTalk` | [Avg_4_TalkCtrl:SetMainRoleTalk](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1311) | 112229 | 8 | 2 | Open |
| `SetTalk` | [Avg_4_TalkCtrl:SetTalk](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1026) | 277105 | 63 | 2 | Open |
| `SetTalkShake` | [Avg_4_TalkCtrl:SetTalkShake](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1267) | 6159 | 2 | 2 | Open |

### Choice systems

Related research: [ordinary-choices](../specifications/ordinary-choices.md), [choice-target-indexing](../specifications/choice-target-indexing.md), [group-selection](../specifications/group-selection.md).

Selected family probes: [choice-results](../tests/choice-results.json), [choice-target-results](../tests/choice-target-results.json), [group-spec-results](../tests/group-spec-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `GetEvidence` | [Avg_7_MajorChoiceCtrl:GetEvidence](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_MajorChoiceCtrl.lua#L576) | 15 | 0 | 1 | Open |
| `SetChoiceBegin` | [Avg_7_ChoiceCtrl:SetChoiceBegin](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_ChoiceCtrl.lua#L316) | 2891 | 0 | 2 | Open |
| `SetChoiceEnd` | [Avg_7_ChoiceCtrl:SetChoiceEnd](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_ChoiceCtrl.lua#L443) | 2896 | 0 | 1 | Open |
| `SetChoiceJumpTo` | [Avg_7_ChoiceCtrl:SetChoiceJumpTo](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_ChoiceCtrl.lua#L416) | 2951 | 0 | 1 | Open |
| `SetChoiceRollback` | [Avg_7_ChoiceCtrl:SetChoiceRollback](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_ChoiceCtrl.lua#L422) | 0 | 0 | 1 | Open |
| `SetChoiceRollover` | [Avg_7_ChoiceCtrl:SetChoiceRollover](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_ChoiceCtrl.lua#L438) | 1554 | 0 | 1 | Open |
| `SetMajorChoice` | [Avg_7_MajorChoiceCtrl:SetMajorChoice](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_MajorChoiceCtrl.lua#L287) | 95 | 0 | 1 | Open |
| `SetMajorChoiceEnd` | [Avg_7_MajorChoiceCtrl:SetMajorChoiceEnd](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_MajorChoiceCtrl.lua#L572) | 90 | 0 | 1 | Open |
| `SetMajorChoiceJumpTo` | [Avg_7_MajorChoiceCtrl:SetMajorChoiceJumpTo](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_MajorChoiceCtrl.lua#L554) | 270 | 0 | 1 | Open |
| `SetMajorChoiceRollover` | [Avg_7_MajorChoiceCtrl:SetMajorChoiceRollover](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_MajorChoiceCtrl.lua#L567) | 265 | 0 | 1 | Open |
| `SetPersonalityChoice` | [Avg_7_PersonalityChoiceCtrl:SetPersonalityChoice](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_PersonalityChoiceCtrl.lua#L212) | 140 | 0 | 1 | Open |
| `SetPersonalityChoiceEnd` | [Avg_7_PersonalityChoiceCtrl:SetPersonalityChoiceEnd](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_PersonalityChoiceCtrl.lua#L349) | 140 | 0 | 1 | Open |
| `SetPersonalityChoiceJumpTo` | [Avg_7_PersonalityChoiceCtrl:SetPersonalityChoiceJumpTo](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_PersonalityChoiceCtrl.lua#L336) | 420 | 0 | 1 | Open |
| `SetPersonalityChoiceRollover` | [Avg_7_PersonalityChoiceCtrl:SetPersonalityChoiceRollover](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_7_PersonalityChoiceCtrl.lua#L344) | 405 | 0 | 1 | Open |

### Phone presentation

Related research: [phone-presentation](../specifications/phone-presentation.md), [phone-choices](../specifications/phone-choices.md).

Selected family probes: [phone-command-results](../tests/phone-command-results.json), [phone-schema-audit](../tests/phone-schema-audit.json), [choice-target-results](../tests/choice-target-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `SetPhone` | [Avg_5_PhoneCtrl:SetPhone](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1017) | 864 | 0 | 2 | Open |
| `SetPhoneMsg` | [Avg_5_PhoneCtrl:SetPhoneMsg](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1067) | 62190 | 0 | 2 | Open |
| `SetPhoneThinking` | [Avg_5_PhoneCtrl:SetPhoneThinking](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1171) | 10 | 0 | 1 | Open |
| `SetPhoneMsgChoiceBegin` | [Avg_5_PhoneCtrl:SetPhoneMsgChoiceBegin](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1223) | 1826 | 0 | 1 | Open |
| `SetPhoneMsgChoiceJumpTo` | [Avg_5_PhoneCtrl:SetPhoneMsgChoiceJumpTo](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1291) | 3912 | 0 | 1 | Open |
| `SetPhoneMsgChoiceEnd` | [Avg_5_PhoneCtrl:SetPhoneMsgChoiceEnd](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1317) | 1812 | 0 | 1 | Open |

### Audio requests

Related research: [audio-commands](../specifications/audio-commands.md).

Selected family probes: [audio-command-results](../tests/audio-command-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `Comment` | [AvgPanel:Comment](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L842) | 488 | 3 | 1 | Open |
| `SetAudio` | [AvgPanel:SetAudio](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1085) | 134844 | 8 | 1 | Open |
| `SetBGM` | [AvgPanel:SetBGM](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1039) | 41217 | 6 | 1 | Open |

### Transitions and video

Related research: [execution-scheduler](../specifications/execution-scheduler.md), [linear-replay](../specifications/linear-replay.md), [transitions-and-video](../specifications/transitions-and-video.md).

Selected family probes: [scheduler-results](../tests/scheduler-results.json), [linear-trace-results](../tests/linear-trace-results.json), [transition-schema-audit](../tests/transition-schema-audit.json), [transition-command-results](../tests/transition-command-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `PlayVideo` | [Avg_3_TransitionCtrl:PlayVideo](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L345) | 30 | 0 | 1 | Open |
| `SetFilm` | [Avg_3_TransitionCtrl:SetFilm](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L131) | 7053 | 0 | 2 | Open |
| `SetTrans` | [Avg_3_TransitionCtrl:SetTrans](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L160) | 72694 | 10 | 2 | Open |
| `SetWordTrans` | [Avg_3_TransitionCtrl:SetWordTrans](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L312) | 5 | 0 | 1 | Open |

### Intro and scene headings

Related research: [intro-and-scene-headings](../specifications/intro-and-scene-headings.md).

Selected family probes: [intro-schema-audit](../tests/intro-schema-audit.json), [intro-command-results](../tests/intro-command-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `NewCharIntro` | [Avg_6_MenuCtrl:NewCharIntro](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_6_MenuCtrl.lua#L587) | 222 | 0 | 2 | Open |
| `SetIntro` | [Avg_6_MenuCtrl:SetIntro](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_6_MenuCtrl.lua#L512) | 2682 | 0 | 1 | Open |
| `SetSceneHeading` | [Avg_6_MenuCtrl:SetSceneHeading](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_6_MenuCtrl.lua#L491) | 2599 | 0 | 1 | Open |

### Bubble dialogue player

Related research: [bubble-player](../specifications/bubble-player.md).

Selected family probes: [bubble-selection-results](../tests/bubble-selection-results.json).

| Command | Pinned runtime path | Story rows | Fleeting rows | Editor form matches | Full command contract |
|---|---|---:|---:|---:|---|
| `SetBubble` | [separate bubble player](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/AvgBubble/AvgBubblePanel.lua#L40) | 2475 | 0 | 1 | Open |
| `SetBubbleUIType` | [separate bubble player](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/AvgBubble/AvgBubblePanel.lua#L40) | 820 | 0 | 1 | Open |

## Completion rule

Change a command's contract state only after its source parameters and editor representation have been reconciled, its handler path and effects have been traced, blocking and asynchronous behavior have been established, relevant assets have been identified, and focused checks exercise those claims. Record source/build mismatches and unverified behavior beside the result. The current map does not mark any command complete.
