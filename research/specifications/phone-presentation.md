# Phone messages and thinking mode

This is an initial source-backed contract for `SetPhone`, `SetPhoneMsg`, and `SetPhoneThinking` in `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`. The installed phone prefab is exported separately at [`avg_5_phone.hierarchy.json`](../assets/viewer-ui/hierarchies/avg_5_phone.hierarchy.json). The repository source and installed prefab have not been shown to come from the same build. Structural nodes do not establish exact pixels or working runtime behavior.

## User-facing structure visible in the prefab data

```mermaid
flowchart TB
  Phone["Avg_5_Phone prefab"]
  Phone --> BG["Background and mask"]
  Phone --> Adapt["AdaptedArea / rtRoot"]
  Adapt --> Chat["GoChatList / PhoneRoot"]
  Chat --> Header["goTitle\ncontact icon, name, signature"]
  Chat --> List["sv / grid\nscrolling message timeline"]
  List --> Bubbles["goLeft and goRight\ntext or image messages"]
  List --> System["goMiddle\nsystem message"]
  List --> Choices["goSelection\ntext or image replies"]
  List --> Typing["goNextItemLeft / goNextItemRight"]
  Adapt --> Input["maskInput / rtInputRoot\nreply composer"]
  Phone --> Thinking["main role overlay\nthinking text and continue button"]
```

The Lua selects left or right message rows based on message type, displays image rows in place of text, inserts centered system messages and typing indicators, and distinguishes text choices from image or emoji choices. `SetPhoneThinking` controls a separate main-role overlay. These are component roles from source and prefab names. The [extracted UI asset sheet, page 4](../visuals/viewer-ui-assets/page-004.png) includes phone background, line, chat-icon, and emoji candidates. Those are individual asset previews, not an assembled screen. Exact visibility, geometry, font metrics, animation curves, canvas adaptation and visual state need game-frame comparison.

## Story-to-phone input and continuation path

```mermaid
sequenceDiagram
  participant Story as Story row
  participant Panel as AvgPanel scheduler
  participant Phone as Avg_5_PhoneCtrl
  participant State as Contact message history
  participant View as Phone prefab view
  participant User as Player input
  Story->>Panel: dispatch SetPhoneMsg(params)
  Panel->>Phone: SetPhoneMsg(params, internal flags)
  Phone->>State: resolve text or image, append row
  Phone-->>Panel: return -1 (wait)
  Phone->>View: refresh chat list and optional voice
  User->>Phone: tap Go On
  alt voice playing and WaitAudioDone is true
    Phone-->>User: keep waiting
  else voice is absent, finished, or skippable
    Phone->>Panel: RUN next story row
  end
```

The observed source path is command dispatch into `AvgPanel:RUN`, which invokes the phone controller and interprets its return value; input later routes through `OnBtnClick_GoOn`. The diagram omits transitions initiated by phone choice commands and auto-play timing. It describes source control flow, not a proposed UI framework.

## `SetPhone`

| Position | Pinned source interpretation |
|---:|---|
| 1 | Movement/action mode. Mode 0 opens the phone and selects a contact. Mode 1 closes it. Mode 2 moves left and reveals the reply field. Mode 3 moves to center. Mode 4 selects a contact and enables message-record mode. |
| 2 | History clearing flag. The handler clears the current contact history when this number equals `0`. |
| 3 | Contact ID, used by modes 0 and 4. |

Modes 0–3 appear in the editor's `PhoneAnim` option list. The source handler also implements mode 4. It occurs in 30 of 864 `SetPhone` rows across the scanned locale/config corpus. The editor serializer writes the selected mode number, but the visual dropdown defines four options. How mode 4 appears in the original form and whether an untouched editor save preserves it are not verified. An independent editor should retain the raw numeric value even if it has no control for the behavior yet.

Mode 0 returns 1 second for normal entry. If `RecordMsg` was set, it schedules the entry animation after 0.1 seconds and returns 1.1 seconds. Mode 1 returns 0.6 seconds. Mode 2 returns 0 while it starts a 0.4-second horizontal tween and a reply-field tween. Mode 3 returns 0.4 seconds. Mode 4 returns 0 and sets `RecordMsg`. Scheduler return and animation duration are distinct in mode 2. Clearing history acts on the previously selected contact before the new contact is assigned. These timings and state changes come from [`SetPhone`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1017) and its [`PhoneAnim` choices](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L175).

## `SetPhoneMsg`

| Position | Source meaning |
|---:|---|
| 1 | Message kind. Values 0–5 map to incoming text, direct reply, reply-choice bubble, incoming image/emoji, reply image/emoji, and centered system message. |
| 2 | Character ID used to resolve the message speaker and portrait. |
| 3 | Text for text kinds, or a resource name for image/emoji kinds. |
| 4 | For image kinds, value 1 selects an image resource and other values select an emoji resource. |
| 5 | Optional voice event/resource name. |
| 6 | Voice-finish gate. The editor option is named `WaitAudioDone`. The runtime stores it as `bNeedWaitVoiceFinish`; [Go On returns early](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L192) while voice plays when this value is true. |
| 7 | Chinese male text variant. |
| 8 | Japanese female text variant. |
| 9 | Japanese male text variant. |

For message kinds 0, 1, 2 and 5, the handler passes positions 3, 7, 8, and 9 through the locale/gender fallback before processing text markup. Image and emoji kinds use position 3 as an asset name. Image geometry is computed from the loaded sprite dimensions and the phone's fixed-width constant. Incoming/reply/system variants also choose different message sounds and history-log types. A nonempty voice name is played when the message row becomes the last visible timeline row.

Each stored message receives an internal process key when supplied by the caller. If the same process key already exists for the current contact, `SetPhoneMsg` refreshes the list and returns without inserting a duplicate. That key and the `bWaitRefresh` argument are internal controller arguments, not story parameters. Ordinary story calls append the message and return `-1`, suspending `AvgPanel` until phone input continues it. During `RecordMsg`, the handler returns `0` so the story can advance through the recorded sequence. Reply-choice messages start the composer-hide tween and defer one scroll refresh by 0.5 seconds. See [`SetPhoneMsg`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1067), [`SetPhoneMsg` editor form](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1140), and [`AvgPanel:RUN`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L740).

### Schema mismatch to preserve

The evaluated [`AvgCmdDefine.SetPhoneMsg`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L1541) entry declares six parameters for `SetPhoneMsg`. `CmdInfo`'s visualized constructor, parser and serializer access positions 1 through 9, and the runtime handler also reads positions 1 through 9. The extra localized fields are therefore part of the editor and runtime behavior despite being absent from the declared schema descriptor. In the scanned corpus, all 62,190 rows have positions 1–6, 62,157 have position 7, and 50,269 have positions 8 and 9. These are locale/config row counts, not unique stories. Do not generate the editor form or Lua serializer from the six-field definition alone.

## `SetPhoneThinking`

Positions 1–4 select body, face, emoji and thinking text. The runtime also reads optional position 5 as an alternate string for a male player. It reveals the selected text over `_CalcTextAnimDuration`, enables the thinking continue button when that timer finishes, and returns `-1` while waiting for player or auto-play continuation. Continue hides the overlay and resumes the regular phone Go On path. The editor schema and custom serializer expose four parameters. No position-5 value occurs in the ten scanned `SetPhoneThinking` rows. Preserve it if encountered in another file or build, and treat the optional runtime behavior as unexercised by this corpus. See [`SetPhoneThinking`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua#L1171) and its [`CmdInfo` form](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L1205).

## Portable domain and editor behavior

Represent phone history as ordered per-contact messages with message kind, sender, resolved text/resource, optional voice request, voice-finish policy, internal process identity, and any choice group state. Keep locale selection, page/voice gates and command scheduling in the story/runtime layer. The presenter receives message-state updates and timed transition requests. It can arrange chat bubbles on different screen shapes without changing story cursor semantics.

The editor needs the three command forms plus multilingual `SetPhoneMsg` fields. Preserve unknown or hidden positional tails on load and export. Display unavailable command values as diagnostics without rewriting the source. The current source editor's `SetPhoneMsg` form reads/writes all nine positions, while its declaration table only lists six. This is an observed mismatch in source structures, not a recommendation to reduce the story format.

## Verification

`tools/audit_phone_schema.py` evaluates the trusted pinned definitions and 3,356 localized config files and compares runtime/editor parameter indices for all six phone commands. Its output is [`phone-schema-audit.json`](../tests/phone-schema-audit.json). It reports 864 `SetPhone` rows, 62,190 `SetPhoneMsg` rows, ten `SetPhoneThinking` rows, and the phone choice row counts described in [phone-choices.md](phone-choices.md), with no config load failures. Counts include locale variants.

`tools/check_phone_commands.py` executes selected original phone methods with stubbed timers, UI operations, locale, image metadata, Wwise and events. [`phone-command-results.json`](../tests/phone-command-results.json) checks movement returns, history clearing, recorded mode, incoming and image messages, process-key deduplication, and thinking continuation; it also includes selected phone choice checks described in [phone-choices.md](phone-choices.md). The checks do not run the full phone controller, voice callback flow, choice playback, real asset sizing, animation curves, Unity prefab, device layout, or original game build.

Reproduce from the research root with:

```sh
/tmp/ss-unitypy/bin/python tools/audit_phone_schema.py --output research/tests/phone-schema-audit.json
/tmp/ss-unitypy/bin/python tools/check_phone_commands.py --output research/tests/phone-command-results.json
```
