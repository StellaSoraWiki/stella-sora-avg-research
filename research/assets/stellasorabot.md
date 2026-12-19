# StellaSoraBot research

Inspected https://github.com/StellaSoraWiki/StellaSoraBot at commit `4bc0b8d2408081d87cfed6e69df2da87a3169191` (GPL-3.0). This is an independent wiki asset and content pipeline; the local game and the Lua repository may represent different versions.

## Useful existing work

- `character_info/char_sprites.py`, especially `compute_offsets` and `compose`, combines cropped body and expression sprites using `m_RD.textureRect`, `m_Rect`, image heights, and centered frame alignment. `unpack/unpack_image.py` exports sprite images and typetree metadata. We independently applied the same coordinate relationship to the installed Willow bundle with `tools/compose_portrait.py`.
- `story/parse_story.py` tracks selected character states, backgrounds, dialogue, choice and audio events for wiki output. It is a useful second source for candidate semantics, but its dispatcher intentionally handles only a subset of commands, flattens values into strings and emits wiki-oriented rows. It is not a lossless Lua round-trip format or a complete runtime.
- `story/story_audio.py` maps named story sound effects and music through Wwise event banks using wwiser and vgmstream; this suggests a path to demo audio. Its tools generate files under the configured sound directory and can delete a `txtp` directory; inspect and run in an isolated copy, never in the original installation.
- `unpack/unpack_live2d.py`, `tools/live2d_viewer.html`, and `tools/live2d_screenshots.py` export and display Live2D assets. These merit investigation for the commission fixture, which explicitly uses `SetCharL2D`; their existence does not prove AVG playback, exact game animation or matching composition.
- `story/export_story.py` looks for backgrounds under `assets/assetbundles/imageavg/avgbg` and also considers event CG images. A previous note incorrectly attributed `view_sea_underwater` to the Fleeting Glimmers story; that identifier is absent from its Lua file. The disc artwork `4055_B` is a separate resource category; see `../specifications/background-assets.md`.

## Willow output

The installed `char_avg_2d_avg1_160.unity3d` supplies pose `b` body `001` and expressions `002`/`003`. The tool emits `fleeting-character/willow_b_002_composed.png` and `willow_b_003_composed.png` with a JSON manifest beside each, including bundle hash, sprite rectangles and computed face offsets. Visual inspection shows the face aligns plausibly; this is not validation against a game screenshot. Outputs show the reconstructed source sprite, not an in-game screenshot. Position, scale, color, camera, animation, dialogue UI and pixel fidelity are still unverified. The crop and integer rounding are appropriate for this particular pair and require separate validation for rotated or differently packed sprites.

Reproduce, for example:

```sh
/tmp/ss-unitypy/bin/python tools/compose_portrait.py /srv/StellaSora/Persistent_Store/AssetBundles/char_avg_2d_avg1_160.unity3d avg1_160_b_001 avg1_160_b_003 research/assets/fleeting-character/willow_b_003_composed.png
```

The upstream project is GPL-3.0; review licensing before incorporating or distributing its code. The small local tool independently implements the coordinate relationship and records the upstream source for provenance.
