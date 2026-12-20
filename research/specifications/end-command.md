<details>
<summary>Clanker comment using OpenAI</summary>

# `End`: terminal story lifecycle and editor row

This contract describes the pinned `MakoStar/ss-lua` source at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](../sources.md#source-registry). The installed build may differ. The checks run original Lua methods with stubs; they do not establish game-frame fidelity.

## Observed source behavior

### Row shape and editor representation

`End` has no `param` descriptor. The base command definition permits prefixes `ST`, `BB`, `BT`, `CG`, `PM`, and `GD`, labels it with red “结束” text, and sets preview to false ([`AvgCmdDefine.lua:2943–2956`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L2943-L2956)). The source editor visualizer returns `nil`, its parser is empty, and its serializer writes the bare row `  {cmd="End"},` ([`CmdInfo.lua:2161–2170`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L2161-L2170)).

The extracted installed editor prefab inventory has a direct `End` child at `/AvgEditorUI/goCmdConfig/svCmdList/grid/End`, with no parse component and no descendant controls ([`editor-prefab-forms.json`](../commands/editor-prefab-forms.json)). This is hierarchy evidence only; it does not show a rendered editor screenshot or prove the asset and Lua source came from matching builds.

### Player shutdown sequence

`AvgPanel:End` removes the panel's skip-check, skip, resume, speed-up, and voice-duration event listeners. It blocks input, sets `nCurIndex` to `nil`, and looks for the controller named `Avg_9_CurtainCtrl` in its controller list. If `AVG_NO_BG_MODE` is exactly true, it finalizes immediately. Otherwise it asks the curtain controller to end, schedules one timer using the returned duration and callback name `onEnd`, then returns `-1` ([`AvgPanel.lua:782–805`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L782-L805)).

The curtain controller activates its object, requests a fade to alpha `1` over `1` second, and returns that duration ([`Avg_9_CurtainCtrl.lua:13–18`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_9_CurtainCtrl.lua#L13-L18)). The tween itself and its actual pixels are not run by the source probe.

`AvgPanel:RUN` increments the cursor only while it is numeric. Since `End` clears it, and the handler returns a negative value, automatic command progression stops ([`AvgPanel.lua:740–780`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L740-L780)).

`onEnd` clears `AVG_EDITOR_PLAYING`, turns off system BGM, resets speed to `1`, unblocks input, and emits `StoryDialog_DialogEnd`. The background path reaches this method by the scheduled callback; the no-background path calls it directly. Its early return for `nCurIndex == 1` does not trigger after `End`, because `End` already set the cursor to `nil` ([`AvgPanel.lua:807–816`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L807-L816)).

The panel constructor sets no-background mode for story prefixes `BT`, `DP`, and `GD`; the editor sets it for the same three prefixes ([`AvgPanel.lua:87–90`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L87-L90), [`AvgEditorCtrl.lua:702–718`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L702-L718)). Of those prefixes, `BT` and `GD` also appear in `End`'s declared allow-list. `DP` is not listed there; the source's runtime flag and declaration allow-list are distinct observations.

```mermaid
flowchart TD
    Row[End row with no parameters] --> Retire[Remove AVG listeners]
    Retire --> Block[Block input and set story cursor to nil]
    Block --> Mode{No-background mode?}
    Mode -->|yes| Finalize[Finalize immediately]
    Mode -->|no| Curtain[Activate curtain and fade to alpha 1 over 1 second]
    Curtain --> Timer[Schedule onEnd with returned duration]
    Timer --> Finalize
    Finalize --> BGM[Stop system BGM and reset speed]
    BGM --> Unblock[Unblock input]
    Unblock --> Emit[Emit StoryDialog_DialogEnd]
```

## Fleeting Glimmers fixture and checks

The requested `CG_disc4055.lua` story ends at table row 635 with `{cmd = "End"}` and no parameter field ([source line 8158](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua#L8158)). It uses the background path because `CG` is not a no-background prefix in the panel constructor.

[`check_end_command.py`](../../tools/check_end_command.py) executes the original scheduler, `End`, `onEnd`, curtain, and editor methods with Lua 5.5 stubs. It checks the real final story row, background and no-background paths, curtain request, end notifications, parser no-op, serializer output, and extracted form shape. [`end-command-results.json`](../tests/end-command-results.json) records source hashes and the events observed. The test does not allow the timer to elapse; it invokes `onEnd` explicitly to check the callback path.

[`end-row-audit.json`](../tests/end-row-audit.json) is produced by the reusable non-executing [`audit_story_command_rows.py`](../../tools/audit_story_command_rows.py). It parsed all 3,356 pinned config files and found 3,366 `End` rows. Every row has no parameter table. These counts include repeated localized and story entries, not unique stories.

## Portable recreation implications (inference)

Keep termination in the platform-neutral runtime/domain layer. A runtime command should publish a terminal cursor state, an input-block request, a curtain-fade intent when the current mode uses a background, and a finalization event after the source-defined wait. The no-background branch should finalize immediately. The renderer should execute the fade intent and report or schedule its completion; it should not own story cursor state or decide whether the AVG has ended. The editor document operation can insert, display, and export a zero-parameter `End` row without introducing command-specific controls.

This split lets a React/MobX presenter and another engine consume the same terminal state and timing contract while drawing the curtain differently. A recreation still needs runtime/build and screenshot comparisons before describing itself as 1:1.

## Open questions

- What do the three trailing `AddTimer` booleans mean in the host timer API, and do they alter pause, cancellation, or callback ordering?
- What does the player do if a background-mode `End` runs without an `Avg_9_CurtainCtrl` in `_tbObjCtrl`? The method has no fallback before calling the discovered function.
- Does the installed build use the same no-background prefix rules, curtain fade duration, and final dialog event ordering as this source revision?
- What exact curtain texture and compositing result appears in game at 4:3, the 2:1 authoring ratio, and 20:9? No matched reference capture exists.

</details>
