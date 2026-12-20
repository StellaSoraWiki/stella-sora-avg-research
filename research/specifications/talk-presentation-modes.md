# SetTalk presentation modes and prefab mapping

The pinned source controller `Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua:1026–1185` selects a presentation based on positional parameter 1 of `SetTalk`. It routes text to a particular controller field and canvas group, but this selection is only one part of dialogue playback. The prefab join below uses the separately extracted installed `Avg_4_Talk` asset. The repository source and installed build have not been proven equivalent.

| Type | Controller canvas / text field | Source-level distinction |
|---:|---|---|
| 0 | `Talk` / `rubyTmp_Talk` | Normal named talk; source marks fixed text Y. |
| 1 | `SayThink` / `rubyTmp_SayThink` | Shares group with type 2; selects say/think variant. |
| 2 | `SayThink` / `rubyTmp_SayThink` | Thought log type; shares group with type 1. |
| 3 | `Film` / `rubyTmp_Film` | Subtitle path; enables page sound; speaker may be prefixed to content. |
| 4 | `Dialog_1L` / `rubyTmp_1L` | Left one-character dialogue layout. |
| 5 | `Dialog_1R` / `rubyTmp_1R` | Right one-character dialogue layout. |
| 6 | `Dialog_2L` / `rubyTmp_2L` | Left two-character dialogue layout. |
| 7 | `Dialog_2R` / `rubyTmp_2R` | Right two-character dialogue layout. |
| 8 | `Center` / `rubyTmp_Center` | Subtitle path; voiceover log type; content marker controls center background. |
| 9 | `CGTalk` / `rubyTmp_CGTalk` | White waiting treatment. |
| 10 | `FS` / `rubyTmp_FS` | Fullscreen group; white waiting treatment and voiceover log type. |
| 11 | `CGTalk` / `rubyTmp_CGTalk` | Same group as 9 but also sets `bInL2DTalk` true. |

The source raises the selected canvas group's sibling order. When changing groups it starts a fade-out of the previous group, disables its interaction/raycasts and fades the new group in; for types 1 and 2 it also calls the say/think switch, even when the group remains the same. Types 0, 3–7, 9 and 11 resolve a character name. Character ID `"0"` suppresses the name background and changes the log type to voiceover; ID `"1"` uses the player nickname. Exact fade duration comes from controller state and animation behavior, not the illustrative stub values in the test. Type 8 handles a background-off marker; marker constants and subsequent text processing should be taken from the actual controller initialization rather than the probe's synthetic constants.

The Talk prefab also owns camera-aperture frame and center sprites. Its geometry toggle and transition-driven alpha are separate controls; see the [camera-aperture specification](camera-aperture.md).

[The mode data](../assets/viewer-ui/talk-modes.json) joins each probed controller group to one same-named extracted prefab node and records its serialized transform and sprite references. [The visual atlas](../visuals/talk-mode-asset-map.png) shows available sprite exports, not assembled UI. In particular, the one- and two-character dialog nodes reference `db_avg_chat_3` and `db_avg_name_1`; the talk node references `db_avg_chat_1` and `db_avg_name_1`. Referenced objects can also include text, masks, materials, layouts, animation, other descendants and dynamically loaded elements. An empty list means no sprite reference was recorded in that exported subtree; it does not prove a screen renders nothing. A dependency marked “not exported” may be identified in the manifest but lacks a PNG export.

## Requested fixtures

In the raw Fleeting Glimmers rows 357–635, there are 63 `SetTalk` rows: 11 type 0, 4 type 1, 39 type 8 and 9 type 9. Those counts are a linear source inventory, not a verified execution trace. In the actual `DP_multi01` group `1` selector output, four `SetTalk` rows use types 6 and 7 twice each. Thus a renderer limited to the normal single-speaker box would miss most of the requested Fleeting segment and the commission's intended left/right presentations.

`tools/map_talk_modes.py` executes the routing prefix of the original method in Lua 5.5 with stubbed dependencies, checks all twelve group selections, joins the extracted prefab and sprite manifest, and inventories both fixtures. It stops before the canvas transition and rest of `SetTalk`; its fixture counts are not end-to-end playback. It does not assert prefab layout, font and material fidelity, actual display visibility, animation, audio, unsupported type behavior, or version equivalence. Reproduce:

```sh
/tmp/ss-unitypy/bin/python tools/map_talk_modes.py --output research/assets/viewer-ui/talk-modes.json
python3 tools/render_talk_mode_atlas.py --output research/visuals/talk-mode-asset-map.png
```

Repeated mapping output matched byte-for-byte. The atlas is an asset-reference diagram rather than a reference screenshot; the three requested viewport comparisons and video still require deterministic player execution and matching game captures.
