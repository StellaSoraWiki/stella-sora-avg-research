# Dialogue text selection and segmentation

Source: pinned `Lua/utils.lua:450–527,551–573` and `Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua:291–300,1026–1050,1185–1265` ([registry](../sources.md)). This covers a subset of dialogue behavior, not a complete text renderer or playback implementation. The installed build may differ.

## Text fallback

`SetTalk` sends story parameters 3, 7, 8 and 9 to `ProcAvgTextContentFallback` as CN female, CN male, JP female and JP male respectively. The names describe the source fields; localized story files can place localized text in them. For example, both checked English fixture lines are in parameter 8. The selected text depends on text language, voice language, protagonist gender and `MULTI_LANGUAGE_GENDER_TEXT_COMPATIBLE`:

- CN text: candidate order starts CN female, adds CN male for a male protagonist, and adds JP female then JP male (if male) when voice language is JP.
- JP text: starts JP female; adds CN female if compatibility is enabled and JP female is empty; for male, adds JP male and, if compatibility is enabled and JP male is empty, CN male.
- TW, EN or KR text: starts JP female and adds JP male if male; CN voice adds CN female and then CN male if male. If compatibility is enabled, JP voice is selected and both JP fields are empty, CN female and optionally CN male are added.
- Missing fields become empty strings. The function scans the candidate list **backward** and returns the first nonempty string, or empty string if none. Unsupported text language produces an empty result in the shown code.

This is text selection, not selection or decoding of a voice audio file. `SetTalk` separately reads voice name from parameter 5 and voice-wait flag from parameter 6; a nonempty voice name is passed to `WwiseVoice_PlayInAVG`. The sound-bank lookup, actual asset, duration events and voice/text synchronization remain open.

The source then calls `ProcAvgTextContent`: among other steps, `==RT==` becomes a newline, `==PLAYER_NAME==` becomes the player nickname, and language-specific sex substitutions are performed. The upstream `ProcContentWord` and locale replacement data must also be traced; naive string replacement is not a complete implementation.

## Pages and timing

For ordinary dialogue types the controller splits content successively on `==P==` (paragraph), `==B==` (break), and `==W==` (wait). Each resulting page is labeled `Wait` when it precedes another wait-part, otherwise `Break` when it precedes another break-part, otherwise `Paragraph`. Type 10 prefixes pages with `<alpha=#FF>`. The source `string.split` searches for the delimiter literally and retains empty segments, including leading, trailing, and adjacent delimiters. A reusable independent segmenter and source comparisons are documented in [dialogue page progression](dialogue-page-progression.md). The Fleeting Glimmers anchor line contains `==W==`; displaying it verbatim as ordinary text would be incorrect. Full progression, voice completion, auto mode and Live2D behavior still require further verification.

<details>
<summary>Clanker comment using OpenAI</summary>

Types 3 and 8 produce a subtitle page with a timer. `CalcTextAnimDuration` strips angle-bracket tags and newline characters, counts UTF-8 characters through the project's `string.utf8len`, and multiplies by the interval for the language index (0.03 seconds except index 4 uses 0.01 for ordinary dialogue; bubble mode has different constants). The auto-duration marker is mode-specific: type 8 parses a matching `==A...==` marker and uses its number; type 3 is changed to `error: AutoParagraphSignal` before the subtitle path. Type 10 uses an ordinary fullscreen page and `_ProcParagraph` consumes the marker as separate animation timing data. The source paths are [`SetTalk`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1026-L1050), [subtitle handling](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1185-L1204), and [`_ProcParagraph`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L804-L833). Whether language index 4 corresponds to a particular locale must be established from the language table, not assumed. Actual font layout, rich text, ruby, punctuation timing and frame capture remain open.

</details>

`tools/check_dialogue_fallback.py` executes the original fallback against nine selected cases and the two fixture rows; [results](../tests/dialogue-fallback-results.json) record hashes and values. It does not validate page splitting, audio or rendering.
