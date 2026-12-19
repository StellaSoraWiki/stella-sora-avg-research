# Background asset resolution: source-backed observations

Source: `Lua/Game/UI/Avg/AvgPanel.lua:621` and `Editor/AvgEditorPanel.lua:76` at ss-lua commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`; preset `AvgPreset.lua`. The runtime and editor shown there implement the same ordered lookup:

1. `BG_Black` maps to `ImageAvg/AvgBg/BG_Black`.
2. Membership in `BgResName`, `CgResName`, or `FgResName` maps respectively to `ImageAvg/AvgBg/`, `ImageAvg/AvgCG/`, or `ImageAvg/AvgFg/` followed by the name.
3. Membership in `DiscResName` maps to `Disc/{folder}/{name}`, with every `_B` removed from the folder name using Lua `string.gsub`.
4. A name absent from these cases returns nil. Lookup order matters if lists overlap.

`Avg_1_BgCtrl.lua:460–462` applies male/female and personality resource transformations before calling `CreateNewBg`; `:178–190` resolves the path, sets the sprite and sets its native image size. Other control paths must be traced separately. A direct static resolver output is therefore a candidate before those transformations, not necessarily the actual loaded resource. Do not infer crop, screen scale, stage ordering or animation from native image size alone.

For the requested Fleeting Glimmers slice, the real story uses `4055_B`, which resolves to `Disc/4055/4055_B`; it does not use the previously alleged `view_sea_underwater`. `tools/inspect_story_assets.py` evaluates the source's actual resolver against its preset and makes a source-row inventory. `tools/find_story_images.py` scans selected Unity bundles for matching container paths and optionally extracts images, preserving per-bundle provenance and separate hashes. Their manifests document the inspected subset and errors; scanning selected bundles is not proof of global absence. Installed versions can differ, and bundle precedence must be measured rather than assumed.

This is only one layer of a replaceable asset-provider contract: story and execution state identify resources, a resolver chooses a logical path for a specific game context, and an implementation maps that path to versioned assets. Presentation consumes the resolved asset and separately applies source-established layout and animation. Full runtime selection, bundle loading rules and game-frame comparison remain open.

## Reproduction and checks

The local Python environment `/tmp/ss-unitypy/bin/python` had Lupa and UnityPy installed; the source checkout and game paths are environment-specific. From this project root:

```sh
/tmp/ss-unitypy/bin/python tools/inspect_story_assets.py --story /tmp/ss-lua-research/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua --anchor 'The water is at perfect temperature' --output research/stories/fleeting-asset-inventory.json
/tmp/ss-unitypy/bin/python tools/find_story_images.py --inventory research/stories/fleeting-asset-inventory.json --bundle-glob '/srv/StellaSora/Persistent_Store/AssetBundles/imageavg-*.unity3d' --bundle-glob '/srv/StellaSora/StellaSora_Data/StreamingAssets/InstallResource/imageavg-*.unity3d' --bundle-glob '/srv/StellaSora/Persistent_Store/AssetBundles/disc_4055.unity3d' --bundle-glob '/srv/StellaSora/StellaSora_Data/StreamingAssets/InstallResource/disc_4055.unity3d' --output research/assets/fleeting-image-discovery.json --extract-dir research/assets/fleeting-images
```

Both manifests were generated a second time with the same inputs and compared byte-for-byte successfully. The second discovery scanned 402 bundles, matched all nine distinct candidate paths, and reported zero scan errors. This confirms repeatability on these inputs, not correctness of playback, extraction for every possible asset, or installed-version selection.
