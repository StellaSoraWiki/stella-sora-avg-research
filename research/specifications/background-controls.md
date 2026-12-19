# Background commands and scene state

Evidence is the pinned ss-lua commit in [sources](../sources.md), especially `Avg_0_Stage.lua:440–460`, `Avg_1_BgCtrl.lua:96–116,178–203,405–603`, and editor `CmdInfo.lua:21–130`. The installed game may differ. These are source-level rules, not a validated description of pixels. Parameters below use **one-based story Lua indices**, before the stage forwards the command.

## Routing and surface selection

Both commands take stage index at parameter 1. The stage selects `tbStageBgCtrl[index + 1]` and copies every parameter to index minus one before invoking the background controller. `SetBg` also activates stage zero's background controller. The background/foreground selector is parameter 8 for `SetBg` and parameter 15 for `CtrlBg`: only numeric `1` selects foreground; other values select background. Each stage and surface needs independent state. The destination's existence and initialization behavior are engine-dependent and must be modeled instead of silently choosing another stage.

## SetBg: replace image

Story parameters are stage, resource name, effect name, easing, duration, wait flag, transition key and background/foreground selector. The game initializes the offscreen target, loads transition presets and, if a current image exists, fades or otherwise transitions the **old** image when duration is positive. Effect name `"0"` uses its image color alpha; other effect names use a transition texture and effect component, with an optional preset-provided texture override. The tween uses the named ease and `SetUpdate(true)`. Its completion callback reparents the old object to a deletion root; with nonpositive duration the old object is immediately modified and reparented. The controller calls `delChildren` on the deletion root, resolves runtime resource variants, and creates the new image. Creation makes it the first sibling and uses the sprite's native image size. Verify actual Unity sibling/render ordering and disposal timing before converting this to a generic crossfade rule; in particular, the old object's callback merely reparents it and the shown method does not immediately call `delChildren` again.

The handler returns duration only when wait is exactly true and duration is positive; otherwise it returns zero. That is the handler contract, not by itself proof of the scheduler's clock or interruption semantics. Source resource lookup and variant caveats are in [background-assets.md](background-assets.md).

## CtrlBg: transform and appearance

| Story index | Input | Observed operation |
|---:|---|---|
| 1 | stage | Route to the corresponding background controller. |
| 2–3 | pivot x, y | If either is supplied, preserve the other, set the new pivot immediately, and adjust anchored position by `(newPivot - oldPivot) * rectSize` per axis. |
| 4–5 | position x, y | Supplied values replace the corresponding anchored-position components; absent components use the current value after pivot adjustment. |
| 6 | scale | Uniform local x/y scale; z is set to 1. |
| 7 | gray | Set or tween effect grayscale factor. |
| 8–9 | alpha, brightness | Set or tween image color to `(brightness, brightness, brightness, alpha)`; a missing value comes from current image alpha or red channel respectively. |
| 10 | blur | Set or tween blur factor, enabling blur mode/effect as needed. |
| 11 | shake | Non-nil and not `none`: look up preset; a table starts shake, numeric 0 or 1 stops it. Other preset values cause no action in the shown code. |
| 12 | easing | Lookup through the engine's `Ease` table. |
| 13–14 | duration, wait | Positive duration creates tweens for supplied interpolable properties. Return duration iff wait is exactly true and duration is positive, even if no interpolable property is supplied. |
| 15 | surface | Foreground only when numeric 1; otherwise background. |
| 16 | rotation | If numeric, set local z rotation or tween it using `FastBeyond360`. |

The pivot assignment is immediate even for a timed command. Position, scale, gray, blur and rotation tweens call `SetUpdate(true)`; the color tween is constructed with `true` as its last argument. Effects are optimized after gray or blur falls below 0.001, immediately or on tween completion. Exact easing curves, image blend/shader math, shake behavior, tween collisions, lifetime and completion scheduling must be verified against Unity/DOTween behavior and original recordings; their semantics are not supplied by the source-level harness. Nil is an omitted operation, not zero. The editor permits an absent rotation parameter and preserves that older shape in its serializer.

## Fleeting Glimmers implications

The selected story uses 33 `CtrlBg` rows (see [inventory](../stories/fleeting-asset-inventory.json)). On `4055_B`, row 522 sets position `(300,300)`, scale `2`, and rotation `-40` immediately. Row 523 starts a nonblocking 1.5-second position tween toward x `100`, retaining the then-current y. Row 538 starts a nonblocking 16-second move and scale to `(0,0)` and `1`. These examples are source commands, not evidence that a standalone slice begins with correct scene state or that no concurrent operation alters the result. Replay from an established initial state and model the clock rather than converting each `CtrlBg` to an instantaneous frame.

## Canvas and platform boundary

The primary stage allocates an offscreen target of `floor(2500 * RENDERTEXTURE_SIZE_FACTOR)` by `floor(1800 * factor)`, sets orthographic size 9 and a raw-image `sizeDelta` of `(2500,1800)`. Other stages lazily allocate from their preferred sizes, and set orthographic size to preferred height / 200. This does not establish the final screen crop: parent transforms, camera, canvas scaler, render-texture display, safe area, and viewport behavior remain to be traced and measured for 4:3, 2:1 and 20:9. Keep scene operations in a platform-neutral execution model and put Unity-specific geometry, shaders and rendering behind a presentation adapter; a faithful non-Unity adapter must nevertheless reproduce their measured behavior.

## Executable probe

`tools/check_background_control.py` extracts and invokes the original `CtrlBg` with stubbed engine objects. [Results](../tests/background-control-results.json) cover pivot adjustment, optional axis preservation, timed movement and rotation, foreground blur without blocking, brightness preserving alpha, waiting without changed properties, and the real parameters at Fleeting Glimmers rows 522–523. Run:

```sh
/tmp/ss-unitypy/bin/python tools/check_background_control.py --output research/tests/background-control-results.json
```

These probes validate specific control flow and parameters, not pixels, interpolation, actual timing, render ordering, or whole-story execution. `SetTrans` is a distinct full-screen transition controller and has not been specified by this document.
