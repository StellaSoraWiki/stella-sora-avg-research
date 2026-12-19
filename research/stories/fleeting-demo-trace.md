# Fleeting Glimmers: source asset inventory

This replaces an earlier inaccurate trace. In particular, `view_sea_underwater` is not present anywhere in `CG_disc4055.lua`; the earlier missing-asset conclusion was invalid. The earlier background sequence should not be used as evidence.

The pinned English Lua file and the generator hashes are recorded in `fleeting-asset-inventory.json`. One-based source-table row 381 contains the specified water-temperature line. The two preceding `SetTalk` rows put the requested starting point at row 357; rows 357–635 inclusive comprise 279 rows. These are Lua table indices, not file line numbers. This is a linear inventory, not a control-flow or execution trace: state inherited from earlier rows and runtime resource variants still require evaluation.

| Table row | `SetBg` resource |
|---:|---|
| 368 | `beach_wasteland_daylight` |
| 371 | `view_sea_daylight` |
| 395 | `BG_Black` |
| 426 | `white` |
| 437 | `beach_daylight` |
| 438 | `white` |
| 451 | `sky_night_b` |
| 454, 463 | `story_event_10_003` |
| 467 | `sky_night_b` |
| 495 | `beach_daylight` |
| 520, 535 | `4055_B` |
| 569 | `beach_wasteland_daylight` |
| 620 | `sky_dusk_b` |

The source resolver maps `4055_B` to `Disc/4055/4055_B`. `../assets/fleeting-image-discovery.json` records matching installed bundles, hashes, and extracted sprite paths for all nine distinct resolved paths; both persistent and install resource candidates are retained. Which candidate the game actually loads remains unverified. Sprites are source artwork, not screenshots or proof of a rendered frame. The inventory also records the other command counts and raw parameters for selected asset commands; it does not establish effects, exact timings, geometry, animation or audio playback.

Generate the inventory with `tools/inspect_story_assets.py --help`; discover and optionally extract candidates with `tools/find_story_images.py --help`. They execute trusted Lua and inspect local installed assets respectively. See `../specifications/background-assets.md` for the resolver and limits.

## Pre-roll evidence

The starting row 357 does not initialize its surroundings. In the linear source immediately preceding it, row 336 closes a transition with character and talk clearing enabled; row 337 selects `beach_wasteland_daylight`; rows 338–339 set stage and background transforms; row 341 opens the transition; row 344 triggers `se_369`; row 345 creates Willow (`avg1_160`, pose `b`, face `004`); and rows 352 and 356 request faces `005` and `003`. Row 355 also triggers `se_071`. These are commands encountered before the boundary, not proof of exactly what is on screen or audible at the boundary: timing, previous operations, lifecycle, user actions and engine behavior still matter. In particular the stop event at row 366 is in the requested segment, so starting playback with no earlier audio could change its meaning.

`tools/inventory_preroll.py` produces [fleeting-preroll-inventory.json](fleeting-preroll-inventory.json), containing all 356 evaluated rows before the requested start, including raw table keys and candidate control-flow indicators. Repeated generation produced identical bytes. No candidate control-flow names from the tool's explicitly limited list occurred in this prefix; that is not a complete control-flow analysis or execution trace. The tool executes trusted Lua, loses source-only syntax and cannot determine asynchronous state. The eventual player needs to replay from a verified initial state with recorded inputs and deterministic clock, or load a snapshot validated against that replay.

```sh
/tmp/ss-unitypy/bin/python tools/inventory_preroll.py --story /tmp/ss-lua-research/Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua --boundary 357 --output research/stories/fleeting-preroll-inventory.json
```
