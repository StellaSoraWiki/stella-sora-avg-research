# Willow character animation and stage effects

Scope: support a faithful rendering investigation of the Fleeting Glimmers slice, beginning at the two lines before “The water is at perfect temperature” and continuing to the disc end. This note records asset structure and script evidence; it does not establish pixel or timing fidelity.

## Evidence reviewed

- Story commands: MakoStar/ss-lua checkout at `/tmp/ss-lua-research`, file `Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua`. The workspace excerpt `research/assets/_char_anim_segment_raw.lua` is the relevant 4449 onward area. The repository snapshot is pinned in `STATUS.md` to commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`.
- Installed Unity data: `/srv/StellaSora/Persistent_Store/AssetBundles`, including `ui_avg.unity3d` and `char_avg_2d_avg1_160.unity3d` (the character bundle is identified by `/research/assets/character-animation-extract/avg1_160_container.txt`). Asset bundles are a local installed build; they may not match the source repository version.
- Existing hierarchy extracts in `research/assets/character-animation-extract/`, especially `avg_2_char.hierarchy.json`, `avg_0_stage.hierarchy.json`, `avg_1_bg.hierarchy.json`, `fx_watermarks_lp.hierarchy.json` and `fx_sunlight_flip.hierarchy.json`. They expose object names, transforms and component types, not all serialized component data or a rendered image.

## Observed

### Willow character construction

The `char_avg_2d_avg1_160.unity3d` container holds 79 pointers: three sprite atlases (`avg1_160_a`, `_b`, `_c`), 11 PNGs in atlas A and 31 each in B and C, plus the character asset, prefab, `avg1_160_a.prefab` and three atlas assets. This is evidence of a multi-piece character asset, not yet a complete sprite-to-part map. See `character-animation-extract/avg1_160_container.txt` for asset paths and pointer IDs.

The AVG character prefab hierarchy has a UI RawImage route (`t_char/t_instance/shake/rimgChar`) alongside a renderer route (`t_char/t_instance/t_renderer`). The latter contains a Camera and SpriteRenderers named `body_a`, `body_b`, `face_a`, `face_b`, and inactive `body_black`. `shake` has a `ShakeEffect` script and Animator; `rimgChar` has `UIEffectAndTransition` and `Gradient2` scripts. The hierarchy export shows the RawImage configured at 2048×2048 and the `t_instance` scale at 100×100. These facts suggest both a rendered character texture and layered sprite path exist; which path is used at runtime and how body/face variants are combined still needs verification. See `character-animation-extract/avg_2_char.hierarchy.json`.

The selected script slice uses Willow identifier `avg1_160` and includes pose values `a` and `b`, with expression values such as `002` and `005`; `CtrlChar` also carries many nil/empty/default slots and easing/timing values. Preserve positional nils while parsing. Do not treat pose/expression identifiers as sufficient animation specifications: the corresponding character prefab data, clips and handler semantics have not been extracted here.

### Stage and effect evidence in the demo slice

At excerpt lines 4574–4688, the scene changes background to `beach_wasteland_daylight`, issues `CtrlStage` slot 5 with `JingTouYaoHuang`, `Linear`, 1.0 and true, then adds `fx_avg_watermarks_lp` on slot 5. It sets `view_sea_daylight` on slot 5 and applies `CtrlBg` to slot 5 with a 150 value, while slot 0 receives stage offsets (-200,-100), scale 1.3. Read the raw Lua for full argument positions. This demonstrates multiple stage/background slots and a named shake-like stage motion; exact semantics, world units, duration, blend behavior and final framing require handler and runtime confirmation.

The `fx_avg_watermarks_lp` prefab is a root ParticleSystem with `AdventureFXPlayer` and two child particle systems named `drop` and `sp`. The hierarchy alone does not describe emission curves, particle materials, sorting, screen coverage, or time evolution. See `character-animation-extract/fx_watermarks_lp.hierarchy.json`.

The `fx_avg_sunlight_flip` prefab (available in the same UI bundle) consists of a nested group of ParticleSystems / ParticleSystemRenderers. A top child is positioned around (10.99, 5.8), rotated, scaled 1.5, and contains many smaller particle nodes. The clip's relevance to this slice has not been established; do not add it to the scene based on presence alone. See `character-animation-extract/fx_sunlight_flip.hierarchy.json`.

### Composition evidence

`avg_0_stage` and `avg_1_bg` extracts are present, as is `avg_2_char`. Together with the script’s slot 0/5 commands, this indicates scene assembly spans distinct stage, background, and character layers. The character hierarchy’s camera at z=-11 and the large RawImage dimensions are prefab data, not a calibrated screen coordinate system. No evidence reviewed here establishes exact canvas resolution, reference aspect ratio, camera projection, sort order, clipping masks, or safe areas.

## Rendering implications (inference)

- Keep character state as independent pose, face/expression, appearance and motion state, then resolve to the game’s actual atlas frames or rendered character output. Avoid flattening into a single static portrait before checking the runtime route.
- Model stage/background slots separately. A command may change one slot while another remains active; reconstruct pre-slice state by replaying earlier commands or loading a verified snapshot.
- Effects need time-based emitters and draw ordering. Replacing `fx_avg_watermarks_lp` with a static overlay would omit particle motion. `JingTouYaoHuang` appears to be a named stage motion/effect parameter, but its behavior is unverified.
- Match the Unity renderer’s coordinate scaling, camera, sprite pivots, sorting, alpha blending and clipping before judging screenshots. Values in the hierarchy are Unity transform units unless a parent script transforms them.

## Open work to reach defensible 1:1 comparison

1. Parse the character asset and all clips/controllers; map atlas regions to body/face layers and identify the exact render path used for AVG playback.
2. Extract full serialized properties for the character, stage, background and effects, including material, sprite references, renderer sorting, particle curves, animator states and clip lengths.
3. Trace `CtrlChar`, `CtrlStage`, `CtrlBg`, `SetFx`, and motion token `JingTouYaoHuang` through game handlers and connect command duration/easing to frame time.
4. Identify every Willow pose/expression and stage/background/effect state actually active from the target start to disc end; calculate cumulative command timing and transitions.
5. Capture reference frames/video from the installed game for the same segment, with resolution and playback speed recorded. Compare alignment, dimensions, color, animation phase and effect coverage before claiming fidelity.

## Locator notes

- Slice boundaries and initial story context: `fleeting-glimmers-research.md`; command excerpt: `research/assets/_char_anim_segment_raw.lua`.
- Character object/component hierarchy: `research/assets/character-animation-extract/avg_2_char.hierarchy.json`.
- Character bundle contents: `research/assets/character-animation-extract/avg1_160_container.txt`.
- Stage/background hierarchies: `research/assets/character-animation-extract/avg_0_stage.hierarchy.json`, `avg_1_bg.hierarchy.json`.
- Watermark effect structure: `research/assets/character-animation-extract/fx_watermarks_lp.hierarchy.json`.
- Other available particle effect structure: `research/assets/character-animation-extract/fx_sunlight_flip.hierarchy.json`.
