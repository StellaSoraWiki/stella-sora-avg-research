# Bubble dialogue: separate source player

Status: initial source interpretation, not yet tested against the installed game. Source is `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`.

## Architectural boundary

The main `AvgPanel:BindCmdProcFunc` does not bind `SetBubble` or `SetBubbleUIType`, although both are editor-declared and occur in localized configurations. This is not sufficient reason to discard them or label them invalid: `GameCore/Module/AvgManager.lua:18–34` creates a separate `Game.UI.AvgBubble.AvgBubblePanel` in response to `AvgBubbleShow`. The editor uses that event for a `BB` preview, while other preview types use `StoryDialog_DialogStart` (`Game/UI/Avg/Editor/AvgEditorCtrl.lua:1135–1161`). Both players use related Lua story data, but route through different domain behavior and presentation.

## Bubble preparation observed in source

`Game/UI/AvgBubble/AvgBubblePanel.lua:11–24,39–72` initializes bubble type to 1, converts the requested group ID with Lua `tostring`, and loads the locale-specific config. The parser scans all rows with `ipairs`, initially unmatched. A `SetGroupId` turns matching on when its first parameter converted with `tostring` equals the requested group ID, or when the requested ID is `PLAY_ALL_PLAY_ALL`; otherwise matching turns off. While matching, `SetBubbleUIType` replaces the panel's bubble type and `SetBubble` appends the row to the bubble list. Other commands, including `End`, are not appended by this parser. Success requires at least one collected bubble; otherwise it reports failure.

Unlike [main-player group selection](group-selection.md), bubble selection stringifies marker IDs, does not retain `End`, does not insert `SetPhone`, and recognizes the play-all sentinel without the main player's `DP` head condition. The parser maintains one panel-level bubble type as it scans: multiple matching type commands overwrite that value. Confirm resulting presentation behavior in `AvgBubbleCtrl` and the game before inferring per-row styling.

`AvgBubbleCtrl:PopupBubble` (`Game/UI/AvgBubble/AvgBubbleCtrl.lua:188–216`) advances through the selected rows, resolves localized/gendered text from parameters 3, 6, 9 and 10, and uses parameter 5 as a voice identifier. A nonempty voice invokes Wwise playback; otherwise the code schedules the next bubble using a calculated text animation duration. Voice-completion handling, input, display layout, animations and exact text fallback require further tracing and timed captures.

## Specification implications and tests

Keep source document/row preservation common; choose a main-story or bubble execution strategy from the actual entry point, without baking this distinction into a React component. Record bubble group-selection and text/voice behavior as a separate contract with its own fixtures and reference visuals. Do not apply main-player group filtering or assume its scheduler governs bubble playback.

`tools/check_bubble_selection.py` executes the pinned bubble parser in a Lua 5.5 harness and compares it against an independently written selector using the real English `BBm00_01.lua` and synthetic repeated/numeric group markers. Five cases passed, including group 1, play-all and a missing group; source hashes and selected row ordinals are in [bubble-selection-results.json](../tests/bubble-selection-results.json). The test covers selection and final bubble type only, not `Awake`, text/voice timing, visuals, the installed build or arbitrary Lua values.
