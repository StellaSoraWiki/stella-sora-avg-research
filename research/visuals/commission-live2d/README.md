# Commission character playback

[Amber, idle](avg1_103-idle-0060.png) · [Iris, idle](avg1_111-idle-0060.png) · [Amber, presents_a](amber-presents-a.mp4) · [video evidence](amber-presents-a.json) · [behavior and limits](../../specifications/character-live2d.md)

The video takes its motion from DP_multi01 row 8. The isolated model starts from the Cubism default pose. It advances at 60 updates per second and captures every other update for one pass on a neutral 768×768 background. Frame zero is the first update. The original motion and physics files are used with Pixi's artificial breathing disabled and no pointer tracking. The 6144×6144 authored model canvas is fitted to the review square. The game has separate camera, positioning, blending and dialogue behavior. No screenshot or capture from the game was used.

## Reproduce from the project root

Use Python with UnityPy 1.25.4, lz4, Pillow and lupa. The audit evaluates trusted repository Lua. The sampler needs Node with Playwright 1.66.1 resolvable via NODE_PATH, a Chromium executable (tested with headless shell 160.0.8195.19 via CHROMIUM), and FFmpeg with libx264. Put the [Cubism Web Core](https://cubism.live2d.com/sdk-web/cubismcore/live2dcubismcore.min.js), [Pixi 6.5.2](https://cdn.jsdelivr.net/npm/pixi.js@6.5.2/dist/browser/pixi.min.js) and [pixi-live2d-display 0.4.0](https://cdn.jsdelivr.net/npm/pixi-live2d-display@0.4.0/dist/cubism4.min.js) in the library directory as avg-core.min.js, avg-pixi.min.js and avg-cubism4.min.js. These are the same library families used by StellaSoraBot's viewer. The reports record the actual SHA-256 values. Check those before comparing pixels, especially for the unversioned Core URL. The sampler intercepts asset requests locally.

```sh
python tools/index_unityfs.py /srv/StellaSora /tmp/avg-owners.json
python tools/inventory_live2d.py /srv/StellaSora/Persistent_Store/AssetBundles/char_avg_2d_avg1_103.unity3d /srv/StellaSora/Persistent_Store/AssetBundles/char_avg_2d_avg1_111.unity3d --output /tmp/avg-inventory.json
python tools/export_avg_live2d.py /tmp/avg-inventory.json /tmp/avg-owners.json /tmp/avg-models --companions /srv/StellaSora/StellaSora_Data/StreamingAssets/InstallResource
python tools/audit_live2d_requests.py /tmp/ss-lua-research/Lua/Game/UI/Avg/_en/Config /tmp/avg-owners.json /tmp/avg-audit.json
python tools/render_cubism_clip.py /tmp/avg-models /tmp /tmp/avg-audit.json DP_multi01.lua 8 /tmp/amber.mp4
node tools/sample_cubism.cjs /tmp/avg-models /tmp /tmp/stills avg1_103 presents_a 0,30,60,90,120,150,180,209
node tools/sample_cubism.cjs /tmp/avg-models /tmp /tmp/stills avg1_103 idle 0,60,120,180,240,300
node tools/sample_cubism.cjs /tmp/avg-models /tmp /tmp/stills avg1_111 idle 0,60,120,180,240,300
```

The sampler takes explicit frame indices. The clip wrapper uses a one-based source row and requires an exact audited match. A row is an isolated asset test, with no branch selection or automatic execution of other commands. The video report records temporary PNG names and hashes for comparison. The standalone stills have their own manifests. Repeating the two model exports produced identical files. Repeating the eight Amber motion samples produced identical PNG hashes on this machine. Other graphics stacks can differ.
