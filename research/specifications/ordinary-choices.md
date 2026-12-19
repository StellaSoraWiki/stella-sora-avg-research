# Ordinary story choices

This is an initial, platform-independent account of the ordinary choice controller, not the phone-message, major-choice, personality-choice, or bubble variants. Source: `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`, `Lua/Game/UI/Avg/Avg_7_ChoiceCtrl.lua:166–308,316–445`, `AvgPanel.lua:309–401,731–778,846–869`, and `AvgCmdDefine.lua:1794–2021`. Source and installed game build equivalence has not been established.

## Structure and choice presentation

The main panel preprocesses the selected execution table in `ipairs` order, stopping immediately at the first `End` row. Rows after that boundary do not contribute targets in this pass. Each ordinary choice group receives a begin ordinal, an end ordinal, and a map from option keys to target ordinals. `SetChoiceBegin` writes its group ID from parameter 1 and its row ordinal; `SetChoiceJumpTo` writes parameter 2 as a **Lua table key** under parameter 1; `SetChoiceEnd` writes its ordinal. Missing groups are created with zero begin/end and an empty target map. A later occurrence overwrites the corresponding begin, end or exact target key. The per-story map is created if absent rather than unconditionally cleared in this method. In a controlled probe reusing the same panel and story ID, an old ordinary-choice group persisted after loading a table containing only `End`; the phone-choice map was cleared. The normal panel lifecycle and practical frequency of such reuse remain unverified. Group filtering happens before this pass, so row ordinals belong to the selected execution list, not necessarily the editable source file.

`SetChoiceBegin` reads these positional parameters:

| Position | Source use |
|---:|---|
| 1 | Choice group key. |
| 2 | Mask visible when equal to `0`. |
| 3 | Four option visibility-mode values. |
| 4, 11 | Four Chinese/female and Chinese/male text values, respectively. |
| 13, 14 | Four Japanese/female and Japanese/male text values; each missing table defaults to an empty table. |
| 5 | Layout: 0 middle, 1 right, 2 left. |
| 6 | Main character portrait/thought presentation enabled when equal to `1`. |
| 7–10 | Main character body, face, emoji, and thought content. |

These language-oriented field names are those used by the Lua controller; the enclosing localized configuration can contain English strings in the Japanese/female slot, as the fixture below does. Parameter 12 is not used by this method. The editor declaration lists only the first ten parameters, so do not discard later values when importing or editing.

For each of four option indices, the source chooses text as follows: if text language is CN, start with CN/female; when voice language is JP, replace it with a nonempty JP/female value. Otherwise start with JP/female, replace with nonempty JP/male if the player is male, then when voice language is CN replace with nonempty CN/female and finally nonempty CN/male if male. The CN-text branch does not select male text. This description applies to normal populated string tables; missing/nil values interact with Lua `table.insert` and require further testing rather than an assumption that nil equals an empty string.

The group keeps a list of option indices selected previously; a new group starts with an empty list. Exact empty-string text hides an option. For nonempty text, visibility mode 0 is unconditional; mode 1 is visible only if index `i-1` has previously been selected; mode 2 is visible only if **every other index from 1 through 4** has previously been selected. For other mode values, the initial visible value remains true. The test for mode 2 does not skip empty-text options. Selected styling checks whether index `i` is in the history. The controller counts all nonempty options before applying visibility modes; that count drives conditional rollback, not the count of options currently visible.

The command activates the chosen layout, mask and choice canvas, enables interaction, initializes gamepad navigation, optionally displays the main-character thought, disables screen sleep, and returns `-1` to suspend command processing. Its temporary input block starts at 0.4 seconds and adds 0.03 seconds per visible option. `_Set` animates each visible option with a delay of `i * 0.03` seconds, plus 0.2 when main-character presentation is enabled: alpha fades to 1 over 0.2 seconds, position moves to its layout offset over 0.2, and scale sequences through 1.03, 0.99 and 1 over 0.2, 0.1 and 0.1 seconds. Left layout uses horizontal offset `-72 * (i-1)`. The source sets selected text color `#6E8297`, otherwise `#264278`; actual font, anchoring, curves, prefab values and Unity rendering remain to be recovered. These are source tween requests, not measured screen timing.

## Selection and control flow

On button selection the controller adds the one-based option index to history only if absent, starts exit tweens, temporarily blocks input for 0.3 seconds, disables interaction and raycasts, hides the mask, logs the displayed reply text, and plays `ui_choice_click`. Right-side layout additionally emits a phone-reply event. It schedules `_RunNextCmd` after 0.4 seconds. When that callback sees the story panel ID, it hides the choice canvas and invokes the panel's selection jump. The source also emits main-character exit when needed. Input races, callback cancellation and actual timer semantics are not established by these probes.

The panel selection jump checks the group and then looks up its target using `tostring(selectedIndex)`, sets `nCurIndex` to that value and calls `RUN` immediately. Preprocessing stored the parameter exactly as supplied: a numeric target key and a string target key are distinct in Lua. Thus a numeric `1` target is not matched by selection index 1 converted to string `"1"`. If a group exists but that target is missing, the panel sets the cursor to nil and calls `RUN`; the current scheduler returns on nil. If the group is absent it does nothing. When reached at the target ordinal, `SetChoiceJumpTo` is a marker that enables menu buttons and requests an auto-mode check, then returns zero; it is not itself the action which chooses the branch.

`SetChoiceRollback(group, mode)` returns zero and sets a **pending** jump to the group's begin. If mode is 1 and the length of that group's selected-index list is at least its stored nonempty-text count, it instead sets a pending jump to the end. `SetChoiceRollover(group)` always sets a pending jump to the end; `SetChoiceEnd` returns zero. The main scheduler increments the current cursor after a handler returns, then applies the pending jump at the next `RUN`. Invalid/uninitialized histories or target structures may raise errors; no general malformed-story behavior is promised here.

## Executable evidence and boundaries

`tools/check_choices.py` loads the selected original source methods into Lua 5.5 with recorded UI stubs. Six probes pass: the first choice in `_en/Config/STsp_13_02.lua` row 183; visibility/history/count; the empty-option mode-2 edge; language/voice/gender selection; rollback and rollover; and string-key target lookup. Results and SHA-256 hashes are in [choice-results.json](../tests/choice-results.json). Run from the research root:

```sh
/tmp/ss-unitypy/bin/python tools/check_choices.py
```

These method probes do not execute the preprocessor, actual selection callback, timers, Unity tweens, localization pipeline, gamepad, installed game, or images. The independently tested target-indexing tool and preprocessing checks are documented in [choice target indexing](choice-target-indexing.md). A portable runtime should expose ordered option state, history, suspension and timestamped effects independently of presentation, while preserving source key types and original rows in the editor. React/MobX or another frontend may display that state, but must not replace source-defined branch behavior with its own. More source tests, full target preprocessing, other choice types, asset extraction and original-game comparisons remain necessary.
