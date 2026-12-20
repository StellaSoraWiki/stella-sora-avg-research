# Camera aperture command and transition handshake

This document records `SetCameraAperture` in the pinned `MakoStar/ss-lua` source at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](https://github.com/MakoStar/ss-lua/tree/3992508e999f96ea1bde3585d6a1c232d03a3d15), and the separate aperture event emitted by `SetTrans`. Installed prefab observations are from the local `ui_avg.unity3d` bundle with SHA-256 `a7a68fb34ed0e5a99cfe01a9599f99fdaa35aad6c535b78eb98e2f69946b446f`; equivalence to the pinned Lua repository is not established.

## Source locators

| Evidence | Location |
|---|---|
| Command and aperture event listener | [`Avg_4_TalkCtrl.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1352-L1374) |
| Talk controller node and event bindings | [`Avg_4_TalkCtrl.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L9-L16), [`event map`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L277-L287) |
| Transition event arguments | [`Avg_3_TransitionCtrl.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_3_TransitionCtrl.lua#L278-L293) |
| Editor form parser, serializer, and default | [`CmdInfo.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1104-L1117) |
| Base definitions | [`AvgCmdDefine.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua) (full table scan; no matching entry) |
| Editor preview groups and quick-preview dispatch | [`AvgEditorCtrl.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L544-L555), [`preview routing`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1538-L1573), [`AvgEditorQuickPreview.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgEditorQuickPreview.lua#L379-L385) |
| Source usage example | [`STev_07_06.lua`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/_en/Config/STev_07_06.lua#L4459-L4474) |
| Installed prefab evidence | [Talk hierarchy](../assets/viewer-ui/hierarchies/avg_4_talk.hierarchy.json), [sprite manifest](../assets/viewer-ui/sprites-manifest.json) |

## Command contract

`SetCameraAperture` has one effective field, `p1: boolean`. The pinned Talk controller maps `true` to `Vector3.one` and `false` to `Vector3.zero` on the inner `CameraAperture` transform. It returns `0` in both cases, so the scheduler proceeds immediately. This is a geometry gate; it does not change the containing CanvasGroup's alpha.

The editor form has a toggle named `tog_Visible`, defaults it to `false`, reads one value, and serializes one value. There is no `SetCameraAperture` entry in the pinned `AvgCmdDefine` table, even though a custom editor visualizer/parser/serializer, a prefab form, a runtime binding, and story rows exist. The scanned corpus has 180 localized rows: 90 true and 90 false. Absence from the base definition table does not establish whether the editor can add a new row through some other route.

## Separate geometry and opacity behavior

The Talk controller listens for `AVG_SetCameraAperture`. Its event handler maps close (`nCloseOpen == 0`) to alpha `0` and open to alpha `1`. When `bWait == true` and `nDuration > 0`, it requests an unscaled CanvasGroup fade using the received duration. Otherwise it sets alpha immediately. The `SetCameraAperture` story command only scales the inner transform; `SetTrans` emits the event that controls parent alpha.

```mermaid
flowchart TB
    Cmd[SetCameraAperture p1] --> Scale[Inner CameraAperture localScale]
    Scale --> Hidden[0,0,0 when false]
    Scale --> Visible[1,1,1 when true]
    Trans[SetTrans close/open, duration, wait] --> Event[AVG_SetCameraAperture event]
    Event --> Alpha[Parent CanvasGroup alpha]
    Alpha -->|close| Zero[0]
    Alpha -->|open + wait + positive duration| Fade[Unscaled fade to 1]
    Alpha -->|otherwise| Immediate[Set alpha immediately]
```

`SetTrans` passes the original requested duration to the aperture event. For built-in transition styles 2–7, it separately replaces its own animator duration with a fixed value and forces the wait flag. The aperture listener therefore uses the original duration, not the built-in animator duration. For a built-in style with a nonpositive requested duration, the main transition still has its fixed animator duration, but the aperture event sets alpha immediately. The selected source probe checks the event arguments; the aperture probe checks how the receiving handler applies them.

The English story `STev_07_06.lua` includes an example where `SetCameraAperture(true)` is immediately followed by an opening `SetTrans` with duration `0.25` and wait enabled. Another later row sets it false. This is a corpus example of the separate geometry and alpha controls being used together, not proof of the final game frame.

## Installed Talk prefab structure

The extracted `Avg_4_Talk` hierarchy has a full-parent `====CameraAperture====` CanvasGroup and a child `CameraAperture` transform. The child contains `CameraFrame`, anchored to stretch across its parent with size delta `(-400, -260)`, and `CameraCenter`, centered with size delta `(284, 284)`. The child transform is authored with zero local scale in the inspected prefab export. The frame and center Image components reference sprites exported as `avg_camera_0` and `avg_camera_1`.

These are raw extracted sprites assigned to the two prefab nodes. They are not a composed screenshot, and the hierarchy dump does not establish final scaling, clipping, animation, color, or exact device presentation.

![Sprite assigned to CameraFrame](../assets/viewer-ui/sprites/ui_big_sprites__avg_camera_0.png)

![Sprite assigned to CameraCenter](../assets/viewer-ui/sprites/ui_big_sprites__avg_camera_1.png)

Structural details are in the [prefab hierarchy](../assets/viewer-ui/hierarchies/avg_4_talk.hierarchy.json) and [sprite manifest](../assets/viewer-ui/sprites-manifest.json). The bundle path is `/srv/StellaSora/Persistent_Store/AssetBundles/ui_avg.unity3d`. A Unity build/version match to the source repository remains unverified.

## Editor routes

The extracted editor form `/AvgEditorUI/goCmdConfig/svCmdList/grid/SetCameraAperture` has a `tog_Visible` toggle and the custom `CmdInfo` methods populate and serialize its one boolean. The editor assigns the command the gray stage/control color category.

The standard command-preview groups in `AvgEditorCtrl` list `SetFilm` and `SetTrans` in group C, but not `SetCameraAperture`; the `AvgEditorQuickPreview` dispatch path has no named `QP_SetCameraAperture` method. The inspected standard preview buttons therefore have no listed route for this command. Other editor preview routes have not been ruled out. The structural form and source/build correspondence are not visually validated.

## Proposed portable model

Keep the two pieces of state separate:

- `apertureGeometryEnabled`: the command-controlled child scale, changed immediately and without a scheduler wait.
- `apertureOpacity`: the parent alpha target and optional unscaled fade request produced by transition events.

The runtime should emit serializable requests such as `SetApertureGeometry(enabled)` and `FadeAperture(opacity, duration, clockMode)`. A renderer owns how the frame and center sprites are composed, scaled, clipped, and animated. It must not merge geometry enablement with opacity or make either request advance the story cursor.

```mermaid
flowchart LR
    Lua[Preserved story row] --> Domain[AVG runtime state]
    Domain --> Geometry[Geometry intent]
    Domain --> Opacity[Alpha target or timed fade]
    Geometry --> Port[Presentation adapter]
    Opacity --> Port
    Port --> Unity[Unity prefab sprites]
    Port --> Web[React + MobX view]
    Port --> Roblox[Roblox UI]
```

Exact values and timing belong to the domain contract; sprites, clipping, and viewport layout belong to a presentation adapter. Compare all three requested aspect ratios against game captures before deciding how the camera frame adapts.

## Deterministic evidence

- [`camera-aperture-schema-audit.json`](../tests/camera-aperture-schema-audit.json) loads 3,356 localized configs, measures source/editor field indices and defaults, records the missing base definition entry and preview routes, and counts the boolean values.
- [`camera-aperture-command-results.json`](../tests/camera-aperture-command-results.json) executes the original scale and event-handler methods with mocked Transform, CanvasGroup, and NovaAPI services.
- [`transition-command-results.json`](../tests/transition-command-results.json) checks that `SetTrans` emits its original duration and resulting wait flag to `AVG_SetCameraAperture`.
- Both report files record the pinned source commit and hashes. The local prefab bundle hash and sprite references are recorded above; outputs are not source/build parity proof.

Reproduce from the research root:

```sh
/tmp/ss-unitypy/bin/python tools/audit_camera_aperture.py \
  --output research/tests/camera-aperture-schema-audit.json
/tmp/ss-unitypy/bin/python tools/check_camera_aperture.py \
  --output research/tests/camera-aperture-command-results.json
```

These are source-level and corpus checks, not a game capture or a test of the installed Unity transition animation.

## Open questions

- Does a non-default built-in `SetTrans` style intentionally fade the aperture over the original story duration when its animator uses a different fixed duration?
- How does the aperture frame clip or scale at 4:3, 2:1, and 20:9 in the installed player?
- Does the editor support adding this command despite its absence from the base command definition table, and is there another preview path?
- Which editor or game workflow sets the geometry flag independently from the transition alpha event?
- Do the local sprites and hierarchy match the source version's intended visuals?
