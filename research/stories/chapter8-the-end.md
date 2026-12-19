# Main Story Chapter 8: “The End” (mother story)

## Identification

**Verified:** The requested segment is the English AVG config `Lua/Game/UI/Avg/_en/Config/STm08_19_b.lua` in SRC-01, pinned to repository commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`. Its first command is a `SetIntro` with the episode key `ep_mainline_001`, act label `The End`, chapter title `Mom`, synopsis “Joseph's new weapon catches you off guard, ending your life. The New Star Guild perishes, and Allie blames herself for failing to protect her children. Consumed by grief, Allie leaves Mirage alone for vengeance...”, and trailing value `1`. This matches the referenced wiki title and the “mother story” description. The wiki URL itself was inaccessible to the browser tool; the identification comes from the local story source, not a verified page capture.

Source locator: `SRC-01/Lua/Game/UI/Avg/_en/Config/STm08_19_b.lua`, lines 1–13. Neighboring configs `STm08_19_a.lua` (“Happy Birthday III”) and `STm08_20.lua` (“Sunrise in Mirage”) support its position in the sequence.

## Story data and command trace

The config is a 630,471-byte Lua table. A text scan counted these command occurrences (not a parsed execution trace): 857 `Wait`, 592 `CtrlChar`, 314 `SetTalk`, 308 `SetTrans`, 298 `CtrlStage`, 271 `SetChar`, 246 `SetAudio`, 212 `CtrlBg`, 208 `SetBg`, 170 `SetFx`, 75 `Clear`, 74 `SetFilm`, 38 `SetBGM`, 30 `PlayGradient2Anim`, 25 `SetGoOn`, 20 `SetMainRoleTalk`, 19 `SetHeartBeat`, 16 `SetTalkShake`, 11 `SetFrontObj`, 11 `SetStage`, 6 `PlayCharAnim`, and one each of `SetIntro`, `SetSceneHeading`, `IfUnlock`, `IfUnlockElse`, `IfUnlockEnd`, `JUMP_AVG_ID`, and `End`. These are lexical counts; branch conditions and jumps mean they should not be read as the number of commands executed in a playthrough.

The initial staging establishes `white_room_inside_a` and `fx_avg_eye_ev`; subsequent story commands use many backgrounds, character slots/expressions, effects, BGM and sound IDs. Distinct noteworthy background keys include `mirage_creche_inside_daylight`, `mirage_creche_inside_night`, `desert_notower_daylight`, `hotel_banquet_hall_night`, `story_main_08_003_d`, `story_main_08_003_c`, `story_main_be_08_001`, and `white_room_inside_b`. The script also references effect keys such as `fx_avg_tears_fell`, `fx_avg_allie_blade`, `fx_avg_reminiscence_loop`, and `fx_avg_noise`; BGM keys include `m54`, `m31`, `m113`, `m116`, `m117`, and `m125`; `SetAudio` includes voice IDs prefixed `vo_STm08_19B_...` alongside sound-effect IDs. These are identifiers from the Lua config, not proof of the associated assets’ appearance or exact runtime availability.

End-of-file locators: the last branch/jump-related commands occur around lines 52,103–53,190, `JUMP_AVG_ID` at line 53,190, and `{cmd = "End"}` at line 53,197. The script is heavily command-driven; exact command-to-frame timing and branch outcomes have not been reconstructed.

## Asset mapping and evidence limits

**Observed installed build:** `/srv/StellaSora/StellaSora_Data/StreamingAssets/InstallResource` contains Unity bundles including `imageavg-19.unity3d` and numerous `char_avg_2d_avg*.unity3d` bundles. The installed game tree also has `Persistent_Store/AssetBundles`. This establishes that relevant AVG and character bundle families are present, but does not establish which bundle supplies each referenced background, character, effect, BGM, or voice item.

**Not yet verified:** exact mapping from config IDs (`white_room_inside_a`, `avg3_173`, `fx_avg_tears_fell`, `m54`, etc.) to assets inside the installed Unity bundles; whether SRC-01 matches the installed build; exact localized story text outside the English config; full branch interpretation; and a visual/runtime capture of this segment. Preserve the distinction between repository source and installed game data, as required by the research workspace instructions.

## Sources and reproducibility

- **SRC-01:** MakoStar/ss-lua, commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`, `Lua/Game/UI/Avg/_en/Config/STm08_19_b.lua` (temporary checkout path `/tmp/ss-lua-research/...`).
- **SRC-02:** installed game at `/srv/StellaSora`; relevant file family observed under `StellaSora_Data/StreamingAssets/InstallResource/`. Build and bundle hashes were not recorded, so this is not a pinned asset observation.
- User-supplied wiki page: <https://stellasora.miraheze.org/wiki/Main_Story/Chapter_8/The_End> (not retrievable in this investigation).
