# Character portrait composition and positioning

Status: source-derived, partially tested with Lua stubs, not visually validated against the game. Lua source is `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`. Local bundle and prefab hashes belong to the installed build and are not established as identical to that source.

## Asset and scene pipeline

`BaseCtrl:GetAvgPortrait` (`Lua/GameCore/UI/BaseCtrl.lua:795–818`) resolves body sprite `Actor2D/CharacterAvg/{id}/atlas_png/{pose}/{id}_{pose}_001.png`, optional face sprite with the requested face suffix, and optional black-body sprite with fallback to the normal body. It loads `{id}.asset`, then calls `GetOffsetData(PanelId.AvgST, indexOfPose(pose), true, 0, 0)` and returns the resulting position and scale. The pinned Lua maps `PanelId.AvgST` to 99 and `indexOfPose` uses an ordered alphabetic pose list beginning `a`, `b`, `c` (`PanelId.lua:85`, `utils.lua:233–340`).

`Avg_2_CharCtrl:_SetPortrait` (`Avg_2_CharCtrl.lua:325–347`) puts the character root under the selected stage character root, sets its initial transform to identity, resolves the resource reuse ID, assigns body and face sprites to renderer B, hides the face by setting its scale to zero if no sprite exists, and assigns the returned offset and scale to the RawImage. This clarifies the earlier hierarchy-only uncertainty in [character-animation-research.md](../assets/character-animation-research.md): the Lua actively uses the render-to-RawImage path.

The installed `Avg_2_CHAR` prefab contains body A/B and face A/B SpriteRenderers, with sorting orders 0, 1, 2, 3 respectively, and an orthographic camera with size approximately 10.24; the RawImage has a 2048×2048 authored rectangle. Its fields are in `research/assets/viewer-ui/viewer-ui-components.json`, nodes `Avg_2_CHAR/t_char/t_renderer/*` and `Avg_2_CHAR/t_char/t_instance/shake/rimgChar`. The Lua allocates a square render texture with side `floor(2048 * Settings.RENDERTEXTURE_SIZE_FACTOR)` (`Avg_2_CharCtrl.lua:109–112`); the pinned default factor is 1, changed to 0.8 on mobile (`Settings.lua:8–12`). Camera output, transparency, blending, color space, texture filtering and actual final pixel bounds still require runtime validation.

`tools/extract_character_offsets.py` extracts the raw offset asset of any named character from a specified Unity bundle without changing the source. For Willow, [offsets.json](../assets/fleeting-character/offsets.json) records three entries for panel 99 and pose indices 1–3. Pose `b` (index 2) serializes `fX1=0`, `fY1=0`, `fS1=1`, `fX2≈19.0518`, `fY2≈97.6406`, `fS2=1`, plus emoji/head frame entries. **Do not assume which set `GetOffsetData(..., true, ...)` returns:** that method's implementation has not been recovered. These are asset values, not measured viewport coordinates.

## Position coordinates and aspect ratios

`PosPercentToV2` (`Avg_2_CharCtrl.lua:210–222`) computes anchored UI coordinates from input `(x,y)`. Let `W` be `CURRENT_CANVAS_FULL_RECT_WIDTH`, `D=DESIGN_SCREEN_RESOLUTION_WIDTH` and `H=DESIGN_SCREEN_RESOLUTION_HEIGHT`:

```text
if x <= 0:      X = W*x - W/2
else if x >= 1: X = W*(x-1) + W/2
else:           X = D*x - D/2
Y = H*y - H/2
```

`Settings.lua:5–7` initializes D=2160, H=1080, W=2160. `PanelManager.lua:399–405` can update W from a canvas RectTransform's rect width; it is a canvas-space measurement, not automatically the viewport pixel width. When W differs from D, the formula can be discontinuous at 0 and 1. Preserve the boundary tests exactly, rather than linearly scaling the full screen or clamping x. For partial updates `ParseTargetPos` preserves the current coordinate for each nil input. [character-position-results.json](../tests/character-position-results.json) checks 21 positions and three partial-update cases against the original Lua using synthetic widths; it does not establish actual W at the three target devices.

`SetChar` reads stage, pose, face, position, scale and other properties from ordered arguments; entry positions come from either explicit parameters or the selected preset. `CtrlChar` can update pose/face, position, scale, color/effects and rotation; it returns its command duration only when `bWait` is true and the duration is positive (`Avg_2_CharCtrl.lua:815–...` and `963–1038`). Negative scale is applied as `(s, abs(s), 1)`, so horizontal mirroring and vertical size must be treated separately. Presets, stage bounds, tween updates, execution timing and adaptation need further specification.

## Portrait transitions

`_SwitchPortrait` (`Avg_2_CharCtrl.lua:349–423`) leaves state untouched if both requested body and face are nil or unchanged. A changed body with no face selects face `002`. For a changed body/face with positive requested duration, this method **replaces that duration with 0.33 seconds**, fades out A using `InSine`, fades in B using `OutSine`, and updates the current IDs; when duration is zero it swaps sprites immediately. The controlling `CtrlChar` may separately wait for its original command duration, so a 0.5-second command does not imply a 0.5-second face fade. `_SwitchPortrait` obtains offsets from `GetAvgPortrait` but the shown method does not reapply those returned position/scale values; do not infer a pose-change adjustment without more evidence.

[portrait-switch-results.json](../tests/portrait-switch-results.json) records five checks against the real Lua method with stubbed renderer, tween and asset functions, including zero/positive durations and default face on body change. It establishes method control flow, not Unity tween pixels or actual resource behavior.

## Fleeting Glimmers test points

In `CG_disc4055.lua`, one-based source row 345 sets Willow pose `b`, face `004`, with x `0.55`; row 346 controls x toward `0.5`; row 356 changes face to `003` with requested duration 0.5 and row 357 is the requested first dialogue line. Row 359 changes face to `002`, also with requested duration 0.5. These source rows are test inputs, not a fully reconstructed pre-roll state; previous stage transforms, tween completion, shader effects and input timing still matter. The portrait transition rule predicts a 0.33-second fade if the corresponding face change runs through this method, to be checked in the full runtime and against game frames.

## Next validation

Capture actual `CURRENT_CANVAS_FULL_RECT_WIDTH`, character transforms and matching game frames at 4:3, the authored reference and 20:9. Resolve `Actor2DOffsetData:GetOffsetData`, render-texture sizing, sprite atlas mesh/pivots, parent transforms, presets and tween behavior. Compare the same timed frames and do not claim 1:1 from this isolated source analysis.
