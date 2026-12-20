# Linear replay and presentation handoff

The replay harness runs selected methods from ss-lua commit `3992508e999f96ea1bde3585d6a1c232d03a3d15` against an integer-microsecond clock and stubbed Unity adapters. It executes pre-roll from row 1 and assigns relative time zero at a separate review boundary. Selecting a review boundary must preserve the command requests and pending effect deadlines created before that boundary. Checkpoints are captured after the row's host operations, before its suspension advances the clock.

## Evidence from the reference slice

| Rows | Observed result in the harness | Source |
|---|---|---|
| 356–357 | Both dispatch at relative time zero. The two portrait fade layers finish 330 ms later. The entry checkpoint retains the active fade. | `_en/Config/CG_disc4055.lua` rows 356–357, `Avg_2_CharCtrl.lua:349`, `AvgPanel.lua:731–778` |
| 381–384 | The first page suspends as a Wait page. After the external gate, a separate story Wait advances the clock 500 ms. The character control and continued paragraph dispatch together. | `_en/Config/CG_disc4055.lua` rows 381–384, `Avg_4_TalkCtrl.lua:1026–1265` |
| 523–524 | The background movement request and the blocking 700 ms transition begin on the same tick. | `_en/Config/CG_disc4055.lua` rows 523–524, `Avg_3_TransitionCtrl.lua:160–295` |
| 26, 31, 628 | Head-frame entry or exit selects a clip and uses its length for continuation when wait is enabled. The harness provides lengths shared by the inspected bundle versions and observes waits of 666667, 333333, and 666667 µs respectively. | `Avg_2_CharCtrl.lua:1140–1198`, `Avg_1_BgCtrl.lua:242–259`, `research/assets/avg-clip-times.json` |

These rows are source-level checks. Dialogue gates use a two-second input profile. Clock rounding and callback insertion order for equal deadlines are harness conventions. Unity callback ordering, tween composition, rendering and installed-build equivalence remain unverified. Several command handlers, including background and dialogue, use partial host models. End is a harness terminal marker.

## Portable interface

The story runtime should expose ordered command dispatches, suspension reasons and timestamped presentation requests. Keep resource lengths in an injected metadata provider so a head-frame wait does not depend on a mounted view. External page advances are explicit inputs, which a replay runner can supply from a profile and a live client can supply from its controls. Preserve dispatch order for requests sharing a timestamp. The presentation adapter consumes requests and owns interpolation and drawing. A checkpoint intended for exact visual seeking would also need sampled tween state and callback ownership, which the current request trace does not establish.

The authored test fixture exercises the same CLI independently of the reference story. It checks pre-roll, external input, script wait, and a transition override. The reference check exercises the limits of the contract through row 635 and emits timing and source hashes only.

```sh
/tmp/ss-unitypy/bin/python tools/check_linear_trace.py --output research/tests/linear-trace-results.json
```

See [timing results](../tests/linear-trace-results.json). This linear harness rejects unsupported commands and does not validate the commission group, branches, full player behavior, or any viewport rendering.
