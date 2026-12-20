<details>
<summary>Clanker comment using OpenAI</summary>

# `Clear` and `ClearStage`: scene cleanup contract

This contract describes the pinned `MakoStar/ss-lua` source at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](../sources.md#source-registry). `Clear` is a conditional cleanup command. `ClearStage` is a parameterless runtime reset also called by other systems. The installed game and repository source may differ; neither command has been compared against game frames here.

## `Clear` fields and the source-order conflict

The base declaration at [`AvgCmdDefine.lua:2715–2754`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L2715-L2754) assigns `P.ClrTalk` to position 3 and `P.Wait` to position 4. The editor methods at [`CmdInfo.lua:2069–2114`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L2069-L2114) and the player handler at [`AvgPanel.lua:1169–1184`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1169-L1184) use the reverse: position 3 is the wait flag and position 4 clears dialogue.

| Position | Base declaration | Default | Editor control and runtime meaning | Notes |
|---:|---|---|---|---|
| 1 | Boolean `P.ClrChar` | `false` | `togClearAllChar`: clear active character portraits and Live2D | The input duration and wait control are hidden when false. |
| 2 | Number, label `耗时` (“duration”) | `1` | `inputDuration`: duration passed to the character-clear event | The editor serializes `0` when position 1 is false. |
| 3 | Boolean `P.ClrTalk` | `false` | `togWait`: ask the scheduler to wait for position 2 | Runtime waits only when this is `true` and position 2 is a positive number. |
| 4 | Boolean `P.Wait` | `false` | `togClearTalk`: clear the talk presentation | This event is sent immediately and is not the wait condition. |

The editor nil-row visualizer default is `{true, 1, true, true}`. Since both Boolean defaults are true, that particular row cannot reveal the position-3/4 naming conflict. The parser reads `togWait` into position 3 and `togClearTalk` into position 4, and the serializer writes both positions in that order. The player also reads positions 3 and 4 as wait and clear-talk. Preserve original positions during import/export; do not reorder fields based on the base declaration's option labels.

## Player effects and scheduler behavior

`AvgPanel:Clear` sends `AvgClearAllChar` with position 2 when position 1 is `true`, and sends `AvgClearTalk` when position 4 is `true`. It returns position 2 only when position 3 is `true` and the duration is a positive number; otherwise it returns `0`. The panel therefore waits on the character-clear duration, not on the talk-panel fade.

The character listener clears active non-`none` portrait slots immediately for a missing/nonpositive duration. For a positive duration it requests a character exit and a linear fade to alpha zero over that duration ([`Avg_2_CharCtrl.lua:430–444`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_CharCtrl.lua#L430-L444)). The Live2D listener destroys its instance immediately and does not use the duration ([`Avg_2_L2DCtrl.lua:27–32`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_2_L2DCtrl.lua#L27-L32)). The talk listener kills an active text tween, disables interaction, fades the active talk canvas, stops six talk shake surfaces, and hides the waiting indicator ([`Avg_4_TalkCtrl.lua:543–576`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L543-L576)). That fade is initiated by the event and does not affect the return value from `Clear`.

The editor parser forces positions 2 and 3 to `0` and `false` when position 1 is false. A raw story row can still contain position 1 false with a positive duration and position 3 true; the player would then return that duration even though it sent no character-clear event. Do not normalize such rows silently during source-preserving edits.

```mermaid
flowchart TD
    Row[Original Clear row] --> Map[Keep four source positions]
    Map --> Run[AvgPanel Clear]
    Run -->|p1 true| Char[AvgClearAllChar p2]
    Char --> Portraits[Portraits fade if p2 positive, otherwise clear now]
    Char --> Live2D[Live2D instance destroyed now]
    Run -->|p4 true| Talk[AvgClearTalk immediately]
    Talk --> TalkFade[Talk canvas begins its own fade]
    Run -->|p3 true and p2 positive number| Wait[Return p2 to scheduler]
    Run -->|otherwise| Next[Return 0 to scheduler]
```

## `ClearStage` runtime reset

The main player dispatches `ClearStage` to `AvgPanel:ClearStage` ([dispatch at `AvgPanel.lua:231–238`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L231-L238), [handler at `AvgPanel.lua:1187–1212`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L1187-L1212)). It ignores its parameter, emits speed reset, stage clear, character clear, and talk clear events in that order, stops AVG voice playback, plays `avg_sfx_all_stop`, sends empty BGM requests to tracks 0 and 1 with the source string `1000ms`, then returns `0`. Those reset and audio requests do not block command progression.

The event listeners expand that request across several controllers:

- The stage controller stops seven stage layers, fades six stage images, clears background controllers, hides the front object and heartbeat images, and resets global post-processing ([`Avg_0_Stage.lua:375–424`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_0_Stage.lua#L375-L424)).
- The transition controller clears the film mask and opens transition styles 0–4 with zero duration ([`Avg_3_TransitionCtrl.lua:64–87`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L64-L87)).
- The phone controller schedules its hide path and calls `SetPhone({1, 1})` ([`Avg_5_PhoneCtrl.lua:374–380`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L374-L380)).
- Character, Live2D and talk controllers receive the same clear events described above.

The pinned source contains editor helper methods for `ClearStage`, but no base definition entry, no extracted editor command form, and no story rows in the scanned locale/config corpus. Its editor visualizer returns `nil`, its parser does nothing, and its serializer emits a bare `{cmd="ClearStage"}` row. This is structural source evidence; whether another host path can add or expose it remains unknown.

## Corpus and requested fixture

[`clear-row-audit.json`](../tests/clear-row-audit.json) is a non-executing scan of 3,356 pinned `_*/Config/*.lua` files. It parsed all files and found 10,227 `Clear` rows with four positional fields and no keyed fields. Position 1 is true in 6,751 rows; position 3 (runtime wait) is true in 3,058; position 4 (runtime clear talk) is true in 9,575. Position 2 is numeric in all rows and has 20 distinct raw literal spellings. Counts include repeated localizations and stories.

The requested Fleeting Glimmers slice contains one `Clear`, at row 494 of `CG_disc4055.lua`. Its parameters are `{true, 0.0, true, true}` ([source lines 6366–6372](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua#L6366-L6372)). It requests character and talk clearing, but returns `0` because the duration is zero. `ClearStage` has no story rows in the scanned corpus.

The extracted editor hierarchy has a `Clear` form with `togClearAllChar`, `inputDuration`, `togClearTalk`, and `togWait` ([form entry](../commands/editor-prefab-forms.json)). The hierarchy is structural evidence, not a screenshot or proof that the installed form matches the pinned Lua version. No `ClearStage` form match was found.

## Deterministic checks and limits

`check_clear_commands.py` executes the original `Clear`, `ClearStage`, and `Clear` editor methods under Lua 5.5 stubs. It checks four clear combinations, the reset event/audio order, editor parameter mapping, and the real Fleeting row. The reusable corpus scan is `audit_story_command_rows.py`.

```sh
PYTHONDONTWRITEBYTECODE=1 /tmp/ss-unitypy/bin/python tools/audit_story_command_rows.py \
  --command Clear \
  --value-position 1 --value-position 2 --value-position 3 --value-position 4 \
  --max-distinct-values 20 \
  --output research/tests/clear-row-audit.json
PYTHONDONTWRITEBYTECODE=1 /tmp/ss-unitypy/bin/python tools/check_clear_commands.py \
  --output research/tests/clear-command-results.json
```

The probe does not execute Unity listeners or tweens, inspect actual sound playback, measure canvas fade timing, run the installed build, or compare game pixels. The `ClearStage` event-listener summaries come from source inspection. A 1:1 appearance or source/build-equivalence claim does not follow.

## Open questions

- Which users of the `Clear` base declaration rely on positions 3/4 as labelled, and which rely on the editor/runtime order? Can the mismatch be confirmed in an installed editor interaction?
- Does the actual editor clear-talk fade use the same duration and easing as the source listener, and does its wait control ever include the talk fade?
- How does the game schedule standard portrait exits against the immediate Live2D deletion when `Clear` requests both?
- Is `ClearStage` intentionally internal-only despite its source editor helpers, or can a hidden host path insert it?
- Do installed animation/audio/phone reset effects match the pinned source, and how do the stage fades respond at 4:3, 2:1 and 20:9?

</details>
