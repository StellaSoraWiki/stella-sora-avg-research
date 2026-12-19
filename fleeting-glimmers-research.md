# Fleeting Glimmers: demo boundary and architecture research

Source: MakoStar/ss-lua, commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`, `Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua`.

The requested first spoken line is the `SetTalk` at line 4449: “I'm all geared up. The boat is in your hands.” The next `SetTalk` at line 4506 is “I've got it covered. Stay safe down there, Willow.” The requested reference line is the `SetTalk` at line 4775. The demo ends at the end of the file. Counting from line 4449 gives 279 command occurrences, across 20 command names, including 63 `SetTalk` commands. This is a preliminary text-based count; a parser should verify it.

Starting playback at the first requested line requires the state produced by preceding commands. A correct implementation must replay preceding commands without presenting them, or load an equivalent verified state snapshot. The section around the reference line transitions between stage arrangements and backgrounds, creates Willow in pose `a` with expression `005`, and uses `view_sea_daylight` and a water effect. Earlier dialogue uses Willow pose `b`. Timing, stage clipping, animation and sound must be traced from their handlers, rather than inferred from names.

The installed `ui_avg.unity3d` bundle includes `avg_4_talk.prefab`, `avg_0_stage.prefab`, `editor/avgeditorui.prefab`, 71 editor command-grid prefab entries, animation clips, textures and sprites. `char_avg_2d_avg1_160.unity3d` contains Willow sprite pieces, scene objects, meshes and animation data. SoundBanks include `UI_AVG.bnk` and other banks. Asset presence does not by itself establish a working rendering pipeline or exact audio mapping.

## Separation of responsibilities

* Story interchange: lossless representation of Lua tables, command names, positional parameters (including nil holes), ordering and unknown fields. Exact preservation requirements remain to be validated against the actual importer and writer.
* Runtime domain: command scheduling, flow, story variables, stage and character state, dialogue state, timing, blocking and concurrent actions, and asset identifiers. Specify behavior independently of the rendering platform.
* Presentation contract: declarative scene state and time-based operations, with defined coordinates, layering, interpolation, animation, clipping, input, audio and font metrics. A renderer must implement these semantics; merely swapping UI components does not guarantee pixel-equivalent output.
* Editor domain: command schemas, validation, edits, undo/redo, preview and import/export. Editor view models adapt these to a chosen interface; they should not own story semantics.
* Platform adapters: resource loading, rendering, input, audio and persistence. React/MobX can implement one adapter and Roblox another, provided each supports the required animation and rendering semantics.

## Remaining evidence needed

Trace every command in this segment through its runtime handler and editor schema; recover prefab hierarchy, fonts, sprites, character rig, animation clips, effects and audio event mappings; obtain a reference recording from the game; implement and compare representative frames and timing before claiming 1:1 fidelity. No full video or implementation has been produced yet.
