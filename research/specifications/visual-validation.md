# Cross-aspect visual validation contract

The specification is the primary deliverable. The demo both tests the specification and gives the user visual material to review. No screenshot, video or aspect-ratio adaptation here is currently validated against the game.

## Required matrix

Run the same relevant story checkpoints and playback over each viewport in [aspect-ratio-matrix.json](../tests/aspect-ratio-matrix.json):

| Case | Pixel dimensions | Purpose |
| --- | --- | --- |
| 4:3 | 1440 × 1080 | Narrow viewport adaptation |
| Authored reference | 2160 × 1080 (2:1) | Test at the inspected talk prefab's reference dimensions |
| 20:9 | 2400 × 1080 | Wide viewport adaptation |

The inspected `Avg_4_Talk` prefab's CanvasScaler serializes a 2160 × 1080 reference resolution and scale-with-screen-size/expand settings ([viewer-ui-research.md](../assets/viewer-ui-research.md)). This establishes the **talk prefab's reference**, not that every editor/player canvas or every device has a 2:1 default. The user confirms the game accepts all three viewport aspect ratios on different devices. This is user-provided evidence of support; the exact viewport behavior and corresponding captures remain to be measured. Verify other canvases and the game build; do not assume one scaler determines the final scene. Determine how the game crops, scales, anchors, applies safe areas, and wraps text at each viewport.

## Fixtures and checkpoints

Use both Fleeting Glimmers and commission group 1, with the same story source/build, locale, user variables, prior scene state, dialogue/reveal state, and input decisions for each comparison. The Fleeting Glimmers playback begins two dialogue lines before the given water-temperature line and ends at `End`, after reconstructing inherited state by replay or a verified snapshot. The commission fixture uses the [specified group selector](group-selection.md), with its actual Live2D and dialogue modes. Choose and record checkpoints spanning dialogue, character changes, background changes, FX, transitions, and text-heavy states; report which phenomena are absent rather than claiming complete coverage. The full video remains a desired review artifact, and checkpoint images do not replace it.

For each checkpoint at each viewport, produce: (1) the matching original-game frame, (2) the recreation frame, (3) an aligned difference image, and (4) metadata identifying story file/hash, installed game/build and asset hashes, viewport and actual capture size, locale, variables, state/command identity, input sequence, capture time, animation phase, audio settings, renderer version, safe-area/window settings, and any crop or scaling. Display reference and recreation together at native geometry with the difference available, so the user can inspect them. Also compare timed playback for animation, transitions and audio; isolated stills cannot establish temporal fidelity.

Use deterministic time/input replay and record any nondeterministic game conditions. Compare identical capture dimensions and coordinate systems; document any alignment transform and never silently resize away discrepancies. Report both measured visual differences and subjective review; set explicit tolerances only after capture and inspection. Track background crop, characters, effects, dialogue layout, text glyphs and wrapping, safe areas, interaction elements, and editor layouts separately. A successful narrow or wide case must be compared to the game at that same ratio, not merely to the authored-ratio recreation.

## Editor

Apply the same three viewport targets separately to the original editor and its recreation if the original supports them. First identify its canvas settings, adaptation, relevant command-editing screens and preview behavior; the player prefab's scaler is not evidence for the editor. Record unsupported or inaccessible original editor configurations explicitly.

## Current state

The source sprites and prefab layout exports are available; the aspect matrix is a test specification, not a rendered comparison. No matching in-game captures, recreation video, verified adaptive layout, or difference images exist yet. Open requirements include exact reference captures, game resolution controls and safe-area behavior, deterministic runtime timing, animation rendering, audio, and end-to-end reproduction.

The supplied `/srv/StellaSora` tree was inspected and contains game data and asset bundles, but no game executable was found there; no game process was running during this check. This limits local capture but does not prove a reference is unavailable from another installation or device. Do not substitute a source sprite for an in-game frame.

`tools/compare_frames.py` accepts two frames and a metadata JSON object, rejects dimension mismatch, and writes an unamplified RGB difference, separate alpha difference and exact RGBA statistics without resizing. The caller must supply and verify all capture metadata above; the tool does not establish that the frames show the same state, and it does not analyze timing, color management or perceived similarity. `tools/check_frame_compare.py` checks four synthetic cases; [results](../tests/frame-comparison-results.json) are not a game comparison. The tool uses Pillow and supports all three required dimensions without assuming how the game adapts to them.
