# Audio research: Fleeting Glimmers segment

## Scope and source

Read-only trace of the requested segment in `Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua` from line 4449 through EOF, AVG runtime handlers, and installed Wwise banks under `/srv/StellaSora/Persistent_Store/SoundBanks`. Repository source is MakoStar/ss-lua commit `3992508e999f96ea1bde3585d6a1c232d03a3d15` (see `research/sources.md`); local installed banks are a separate build whose equivalence to repository Lua is unverified. Do not infer that an event name proves a particular sound without resolving the Wwise event/media mapping.

## Story cue inventory

For `SetAudio`, the tuple is `{type, name, duration, wait}`. In the scoped tail, the observed event-name sequence is:

| Lua line | Type | Name | Duration | Wait | Runtime interpretation |
|---|---:|---|---:|---|---|
| 4556 | 0 | `se_369_stop` | 0.0 | false | `PlaySound` with stop-suffixed event name |
| 4565 | 0 | `se_367` | 0.0 | false | one-shot sound effect |
| 4695 | 0 | `se_451` | 0.0 | false | one-shot sound effect |
| 4900 | 0 | `se_491` | 0.0 | false | one-shot sound effect |
| 7078 | 0 | `se_491` | 0.0 | false | one-shot sound effect |
| 7381 | 0 | `se_451` | 0.0 | false | one-shot sound effect |
| 7884 | 0 | `se_432` | 0.0 | false | one-shot sound effect |
| 7934 | 0 | `se_076` | 0.0 | false | one-shot sound effect |

There is a `SetAudio` at line 4415 (`se_071`) just before the requested line 4449, so it belongs to the lead-in if the boundary is strictly honored. A quick scan found no type-1 voice or type-2 stop-voice SetAudio rows in the scoped tail. These are event identifiers, not identified/decoded audio assets.

The first two requested SetTalk commands (lines 4487 and 4544) are the “I'm all geared up…” and “I've got it covered…” lines. Their positional voice-name field is the empty string, so this excerpt does not explicitly bind recorded voice clips to those lines. Many later SetTalk lines likewise have blank voice fields; verify the full table before declaring that all are unvoiced. `SetMainRoleTalk` may independently invoke voice playback and must be traced separately where present.

## Runtime behavior

- `Lua/Game/UI/Avg/AvgPanel.lua:1085-1105`, `AvgPanel:SetAudio`: type `0` calls `WwiseAudioMgr:PlaySound(name)`; type `1` calls `WwiseVoice_PlayInAVG(name)`; type `2` disables voice callback handling and calls `WwiseVoice_StopInAVG()`. Empty names do nothing. If `wait` is true and duration positive, handler returns that duration; a negative duration with type 1 enables voice callback and returns `-1` (wait for voice completion). With the scoped sound-effect rows (`wait=false`, duration `0`), the command does not block.
- `Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua:1026-1060,1256-1260`, `SetTalk`: voice is parameter 5, wait-for-voice flag is parameter 6; a nonempty voice name is passed to `WwiseVoice_PlayInAVG`. The handler returns `-1` for the dialogue interaction lifecycle. This is distinct from an explicit SetAudio event.
- `Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua:156-160` labels the SetTalk boolean as “wait for voice playback to finish”; this validates the parameter's intended meaning. SetTalk schema in `AvgCmdDefine.lua:1325-1379` describes voice and wait fields.
- BGM handling is a separate `AvgPanel:SetBgm` path (near lines 1040-1080): constructs `avg_trackN` events with fade/stop/pause/resume suffixes, sets track state, and optionally waits for duration. Do not conflate this with SetAudio SFX IDs.

## Sound-bank evidence and extraction status

The installed SoundBanks directory contains `AVG.bnk` (21,491,776 bytes), `AVG_Chapter1.bnk` (36,234 bytes), `UI_AVG.bnk` (1,124,342 bytes), `Music_AVG.bnk`, and `Media/*.wem`, plus generated `avg_txtp` and `music_avg_txtp` folders. The large AVG bank and txtp inventory suggest voice/event material is present, but filename proximity does not establish which clip belongs to a story line. No matching `se_*.wem` filenames were found; media files are numeric IDs.

No `wwiser` or `bnkextr` executable was available on PATH in this inspection, and no bank parsing/decoding was performed. Next extraction step: use a compatible Wwise bank parser to resolve event names/IDs from AVG and UI_AVG banks, map referenced media IDs to numeric WEM files, then decode only authorized local assets for listening/duration measurement. Preserve a manifest with bank hashes, event IDs, media IDs, durations and extraction tool/version. This note does not copy or alter game files.

## Timing implications

All scoped SetAudio SFX rows specify duration `0.0` and `wait=false`; they therefore contribute no command-specified delay. `Wait` commands and dialogue interaction still determine sequence timing. The pair of opening SetTalk rows is separated by a `Wait {0.5}` in the Lua, while audio completion waiting is separately encoded by SetTalk's sixth field and the SetTalk voice field is empty in those rows. Exact audible onset, decay, and overlap require playback/reference capture; do not derive them from the scripted 0.5-second wait alone.

## Evidence locators

- Story cue tuples: pinned story file, lines 4449–EOF; audio rows at 4556, 4565, 4695, 4900, 7078, 7381, 7884, 7934.
- Runtime routing: `Lua/Game/UI/Avg/AvgPanel.lua:1040-1105`; `Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua:1026-1060,1256-1260`.
- Parameter labels/schema: `Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua:156-160`; `Lua/Game/UI/Avg/AvgCmdDefine.lua:1325-1379,2519-2540`.
- Installed banks: `/srv/StellaSora/Persistent_Store/SoundBanks/{AVG.bnk,AVG_Chapter1.bnk,UI_AVG.bnk,Music_AVG.bnk,Media/}`. File sizes above are observed at research time, not stable identifiers; hash before comparing future installations.
