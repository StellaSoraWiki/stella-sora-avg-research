# Stage layout and controls

Source: `Lua/Game/UI/Avg/Avg_0_Stage.lua:163–180,194–242,596–763` and `Editor/CmdInfo.lua:130–212` at the pinned commit in [sources](../sources.md). These are source observations, not validated screen measurements. `CtrlStage` transforms the stage raw-image rectangle; `CtrlBg` transforms an individual background or foreground image within a stage. They must not be collapsed into one transform.

## Stage dimensions

`_GetStageSize` uses current full-canvas width and height except in `AvgEditor`, where it substitutes 2160×1080. It returns the following values in Unity canvas units, indexed by the internal stage index:

| Index | Mask size out → in | Mask position out → in | Preferred render size |
|---:|---|---|---|
| 1 | — | — | — |
| 2, 3 | (0,2500) → (1500,2500) | — | current canvas width × height |
| 4 | — | (-2000,-186.3497) → (-1115.467,-186.3497) | 1200 × current height |
| 5 | — | (2000,-186.3497) → (1115.467,-186.3497) | 1200 × current height |
| 6, 7 | (2500,0) → (2500,400) | — | current canvas width × height |

The preferred size is not the final screen extent. Parent transforms, masks, camera, render texture, canvas scaling, viewport and safe area remain to be measured. The editor override above is a source rule, not evidence that the entire editor is globally 2160×1080. The [synthetic size probes](../tests/stage-size-results.json) execute the original method with 1440, 2160 and 2400 canvas widths, in both player and editor modes. These widths are test inputs, not established canvas sizes for corresponding device viewports.

`PosPercentToV2` uses full-canvas width for x values <=0 or >=1 and design width for x strictly between 0 and 1; y follows the same piecewise rule using heights. This function is used by stage front-object positioning; it should not be applied indiscriminately to the absolute position parameters of `CtrlStage`.

## Commands

`SetStage` accepts split type, in/out mode, easing, duration and wait. Its controller index is `split type + 2`, unlike `CtrlStage`'s stage index + 1. Even in/out values enter, odd values exit. The simple tween variants modify mask size or position from the stage-size table. Enter activates the background controller and moves the stage to the last sibling; an immediate exit deactivates and resets effects and alpha, while a timed exit schedules a delayed reset. Other modes delegate to `_PlayStageAnim`, which can replace the duration. It returns the resulting positive duration only if wait is true. Animator assets, sibling rendering order, interruption and exact timing remain unverified.

`CtrlStage` parameters are stage, pivot x/y, position x/y, scale, gray, brightness, blur, shake, ease, duration and wait. Pivot is immediately changed with position compensation `(new-old)*rect size`. Position and scale are applied immediately or tweened; omitted axes retain their existing value. Brightness sets or tweens raw-image RGB uniformly and sets alpha to 1. Shake uses the background shake presets. Tween updates are unscaled as requested by `SetUpdate(true)`. Although the method reads gray and blur parameters and the editor exposes those inputs, the shown method does **not** use either value. This applies to the pinned method only: do not infer that other effects or versions cannot change gray or blur. Return behavior follows the positive-duration plus true-wait rule.

For faithful cross-platform reproduction, keep independent stage state, background state, viewport/canvas mapping and presentation effects separate. Translate these operations into the target renderer only after recovering the transform hierarchy and engine-specific mask and tween behavior. A screenshot comparison at each aspect ratio is still required.
