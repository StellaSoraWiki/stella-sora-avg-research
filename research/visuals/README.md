# Visual asset review

These sheets show extracted installed assets on a checkerboard, not screenshots, recreated scenes, viewport tests or proof of appearance in the running game. Their purpose is to make the source assets inspectable while building the renderer and specification. Transparency, text rendering, animation, materials and layering in game can differ. The original installed build and pinned Lua source may differ in version.

- [Dialogue mode asset atlas](talk-mode-asset-map.png): source-mapped prefab sprite dependencies for all twelve `SetTalk` types, shown as individual assets rather than assembled screens. See the [mode specification](../specifications/talk-presentation-modes.md).
- Fleeting Glimmers background/CG candidates: [page 1](fleeting-background-assets/page-001.png), [page 2](fleeting-background-assets/page-002.png), [manifest](fleeting-background-assets/manifest.json). Different bundle candidates are retained separately, including byte-identical extracted sprites. [Discovery](../assets/fleeting-image-discovery.json) records asset-to-bundle hashes and identifiers; runtime candidate selection remains unverified.
- Willow body, face pieces and composed candidates: [page 1](willow-assets/page-001.png), [manifest](willow-assets/manifest.json). Composition method and limitations are in [StellaSoraBot findings](../assets/stellasorabot.md).
- Extracted viewer UI sprite candidates: [page 1](viewer-ui-assets/page-001.png), [page 2](viewer-ui-assets/page-002.png), [page 3](viewer-ui-assets/page-003.png), [page 4](viewer-ui-assets/page-004.png), [page 5](viewer-ui-assets/page-005.png), [manifest](viewer-ui-assets/manifest.json). Some referenced sprites remain unresolved; this is not the full UI or a complete command inventory. Source and prefab mappings are in [viewer UI evidence](../assets/viewer-ui-research.md) and [sprite dependency manifest](../assets/viewer-ui/sprites-manifest.json).

`tools/asset_contact_sheet.py` produces labeled sheets from any directory of previously extracted PNGs, with per-image hashes, dimensions and page/cell locations in its manifest. Its images are aspect-preserving previews and may be downscaled; consult the original files for pixel work. Page generation is deterministic for the same input, font, Pillow version and settings. The Willow page and manifest were byte-identical across two runs. Output directories can contain old pages from earlier runs: the current manifest defines the valid set. This tool does not extract game assets, resolve bundle provenance or recreate Unity rendering.

```sh
python3 tools/asset_contact_sheet.py research/assets/fleeting-images \
  --output research/visuals/fleeting-background-assets \
  --title 'Fleeting Glimmers: background candidates' \
  --columns 3 --rows 3 --cell-width 600 --cell-height 400
```

The user-requested three-viewport comparisons require game frames and matching deterministic playback; see [visual validation](../specifications/visual-validation.md). No such comparison or faithful video exists yet.

[Commission motion review](commission-live2d/README.md) contains original Cubism model tests with two idle sequences and one isolated story motion. See the [3.5-second video](commission-live2d/amber-presents-a.mp4).
