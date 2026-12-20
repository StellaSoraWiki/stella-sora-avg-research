# Dialogue pages and continuation

This describes source behavior in `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`, `Lua/functions.lua:354–368` and `Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua:390–455,859–885,926–944,1185–1257,1302–1309`. It is an initial behavioral contract; game-build equivalence and timing are not verified. See [dialogue text](dialogue-text.md) for localization and earlier transformations.

## Ordinary page segmentation

After selection and content processing, types other than 3 and 8 split the text in this order: paragraph `==P==`, then each result on break `==B==`, then each resulting part on wait `==W==`. All three delimiter searches are literal. `string.split` preserves empty pieces, even at the beginning or end of a string or between adjacent markers; an empty string itself produces one empty piece. Do not discard these pieces without an independently verified compatibility policy.

Each innermost piece is `Wait` if another wait-piece follows in that break-part, otherwise `Break` if another break-part follows in that paragraph, otherwise `Paragraph`. The existence of another paragraph does not change the last piece of the current paragraph from `Paragraph`. Type 10 prepends `<alpha=#FF>` to every emitted page. Text and command positions in the original document must remain intact for editing.

<details>
<summary>Clanker comment using OpenAI</summary>

Types 3 and 8 take a **different** path: the method creates one `Subtitle` page and starts a timer. Type 8 processes an auto-duration marker there. Type 3 does not: `SetTalk` replaces marker-bearing content with `error: AutoParagraphSignal` before subtitle handling. Type 10 follows ordinary P/B/W page splitting, then `_ProcParagraph` consumes its marker as fullscreen animation timing. See the [SetTalk contract](set-talk.md) for source locators and the selected original-method probe. Do not apply the ordinary segmenter to subtitle types 3 and 8.

</details>

## Completion and inputs

For a completed normal page, `_ParagraphDone` first clears its tween reference. If required voice is still pending, it disables the continue button and scrolling and returns. Otherwise it updates the waiting indicator and button state. A `Wait` page combines its current content without the paragraph alpha treatment and calls `_RunNextCmd`; the page index is **not** incremented there. That panel call is subject to the Live2D and panel-ID gate in `_RunNextCmd`.

`SetGoOn` checks whether the current page exists and is `Wait`. If so, it increments the page index, calls `_ProcParagraph` and resets gamepad UI. It returns `-1` even if it did not advance. Between Wait completion and `SetGoOn`, the story can execute other commands; it is incorrect to assume the next text immediately appears after a fixed pause.

For user input on the story panel, if a text tween exists the click requests `Kill(true)`, clears the tween reference and returns from the handler. Tween completion callbacks may run as a result of `Kill(true)`; their ordering and actual effect are engine-dependent and were not simulated. Otherwise, a click on a `Break` or `Paragraph` combines current content, hides the waiting indicator, and advances to the next page if one remains. On the last page it disables input/scrolling, optionally clears the talk for clear type 0, plays the appropriate page sound if enabled, clears page state and calls `_RunNextCmd`. `Paragraph` uses the alpha-combine path; `Break` does not. Subtitle clicks follow a separate path. Automatic playback, full voice callback behavior, interaction races and Live2D animation events remain separate work.

## Real fixture and checks

In `CG_disc4055.lua` the water-temperature text is row 381, parameter 8. Its initial segment ends at `==W==` after “visibility is great.”; its second segment is ` Ah, days like this...`. Source rows 382 and 383 are `Wait` and `CtrlChar`, and row 384 is `SetGoOn`. This sequence illustrates why page segmentation and the story scheduler cannot be replaced by a generic next-text timer. These are source ordinals and source-method observations, not a measured recording.

`tools/dialogue_pages.py` is a small platform-neutral reference implementation of the ordinary segmentation rule. It accepts already-processed text and rejects subtitle types 3 and 8; it does not execute arbitrary Lua, localize text or run the story. `tools/check_dialogue_pages.py` compares it against the original split function and loop on 16 synthetic edge cases and 612 raw text fields from the two English fixture files. These include the anchor line; the corpus fields have not undergone full substitution and the commission file check is not restricted to group 1. Results and source hashes are in [dialogue-pages-results.json](../tests/dialogue-pages-results.json).

`tools/check_dialogue_progression.py` exercises seven selected original methods with stubbed UI, scheduler and callbacks: Wait then SetGoOn, required-voice blocking, Break click, final Paragraph click, the click-during-tween call, subtitle auto scheduling and SetGoOn outside Wait. See [dialogue-progression-results.json](../tests/dialogue-progression-results.json). No actual audio, Unity tween callbacks, timers, user-input races or game screenshots are exercised.

```sh
/tmp/ss-unitypy/bin/python tools/check_dialogue_pages.py --output research/tests/dialogue-pages-results.json
/tmp/ss-unitypy/bin/python tools/check_dialogue_progression.py
python3 tools/dialogue_pages.py --type 0 --text 'First==W==Second'
```
