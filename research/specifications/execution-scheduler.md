# Main AVG command scheduling

This specifies observed behavior of the pinned Lua source (`AvgPanel.lua:731–778,824–835`, `Avg_3_TransitionCtrl.lua:160–295`, `Avg_4_TalkCtrl.lua:912–925,1026–1265,1302–1309`). It is not a complete player specification. The installed game may differ; timer and Unity behavior are stubbed in the checks below. The separately implemented bubble panel is outside this scope.

## Dispatch and continuation

`RUN` rejects reentrant invocation while `sExecutingCMDName` is a string. Otherwise, it cancels any existing `timerWaiting`, returns if the current index is nil, applies any pending jump target, fetches the current config row, and looks up its command handler. An unknown command logs an error and returns, without incrementing the index. The handler receives its parameter table; the executing marker is set during the call and cleared on normal return. After the call, the current index is incremented if it is still a number. Handler changes to that index matter; an implementation cannot always assume it still points at the dispatched row.

The handler must return a number for the shown code to compare it. A negative value suspends automatic progression. A positive value calls `Wait` with that duration. Zero recursively calls `RUN` immediately. A pending jump is applied at the start of the next `RUN`, after the preceding handler's index increment. This permits nonblocking actions to overlap later actions: handler completion and visual-effect completion are distinct concepts.

`Jump` records its parameter as the pending target and returns zero. `Wait` creates a one-shot timer only for a positive first parameter, applies the current speed rate, and always returns `-1`. Consequently an explicit `Wait({0})` or negative wait suspends without creating a timer in this source. Timer completion clears the reference and calls `RUN`. An external `RUN` while waiting cancels the recorded timer before dispatching. `OnEvent_AvgSpeedUp` sets `nSpeedRate`, global `DOTween.unscaledTimeScale`, and the speed of an existing wait timer. Exact timer clock, pause, cancellation races, callback ordering and DOTween integration require engine-level research.

`SetTalk` and `SetGoOn` both return `-1` in the inspected implementation, but that return alone does not specify how a page completes: the talk controller has its own text reveal, voice, page, player-input, auto-play and Live2D conditions. Its `_RunNextCmd` calls the panel only for the story panel and blocks when an L2D talk is active unless forced by animation event. A recreation must model those events explicitly, not turn every negative return into one generic click.

## Transition durations can override story parameters

`SetTrans` is a separate full-screen transition command. Its story parameters are close/open, style, effect, ease, clear characters, clear talk, duration, wait and transition key. Styles `0` and `1` use the supplied duration and wait for the black or white curtain path. For higher styles, the method subtracts 1 from the style to select a preset animation, triggers `tIn` for close/open 0 or `tOut` otherwise, replaces duration with the table below, and forces wait to true. The table is indexed by the resulting preset number:

| Story style | close (0), seconds | open (1), seconds |
|---:|---:|---:|
| 2 | 0.600 | 0.267 |
| 3 | 0.500 | 0.400 |
| 4 | 1.167 | 0.800 |
| 5 | 0.267 | 0.400 |
| 6 | 0.767 | 0.700 |
| 7 | 0.400 | 0.500 |

The method schedules its own `_Done` timer using the resulting duration and returns that duration when waiting; the panel independently schedules its continuation timer. `AVG_SetCameraAperture` receives the **original** supplied duration and the possibly overridden wait flag. Clear-talk emits an event immediately; character clearing is handled through `_Done`. Ordering when both timers expire at once is not established by this source probe, and animator playback, interruption, transition textures and camera effects still need tracing.

## Fixture check and platform boundary

In Fleeting Glimmers row 523 starts a nonblocking 1.5-second background movement. Row 524 opens style 6 with a story-supplied 0.5 seconds: the Lua handler returns 0.7 seconds and sends the camera-aperture event 0.5 seconds. After that continuation, row 526 starts an explicit 1.01-second wait; rows 528 and 529 start a nonblocking 1.5-second blur and a blocking 0.6-second movement. This is a source-level timing relationship, not proof of final visual overlap or actual animation durations on screen.

A portable implementation needs a command cursor, pending jumps, explicitly represented suspension reasons, a controllable clock and distinct scheduled effects/events. Presenters may consume state or commands but must not own the story cursor or decide timing. A React/MobX renderer and another platform's renderer should receive equivalent deterministic inputs; game parity still depends on correctly reproducing the source's clock, tween and interaction details rather than inventing a convenient unified timer.

`tools/check_scheduler.py` executes the original `RUN`, `Wait`, `Jump`, speed method, and `SetTrans` using fake timers and stubbed scene handlers. [Results](../tests/scheduler-results.json) cover six cases including actual story rows 520–530. Run:

```sh
/tmp/ss-unitypy/bin/python tools/check_scheduler.py --output research/tests/scheduler-results.json
```

This checks selected control flow and timer requests; it does not run timer passage, rendering, tween interpolation, the full story, complete dialogue/input behavior, or the game build.
