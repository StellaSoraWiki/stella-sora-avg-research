<details>
<summary>Clanker comment using OpenAI</summary>

# `SetTalkShake`: shake one dialogue surface

This contract describes the pinned `MakoStar/ss-lua` source at commit [`3992508e999f96ea1bde3585d6a1c232d03a3d15`](../sources.md#source-registry). It specifies the command and its editor fields; it does not establish how `NovaAPI` animates the target or whether the installed game uses this exact source.

## Observed source contract

| Concern | Observed behavior | Pinned source |
|---|---|---|
| Main dispatch | `AvgPanel` binds the command to `Avg_4_TalkCtrl:SetTalkShake`. | [`AvgPanel.lua:168`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPanel.lua#L168) |
| Base declaration | Talk category, `preview = true`, allowed in ST/BT/CG/GD; four fields: target index default 0, preset key default empty, duration default 1, wait default true. | [`AvgCmdDefine.lua:1381–1422`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdDefine.lua#L1381-L1422) |
| Target options | Six indices: ordinary box, protagonist say/think, one-character left/right, two-character left/right. | [`AvgCmdParamOptionDefine.lua:160–167`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgCmdParamOptionDefine.lua#L160-L167) |
| Shake preset registry | `AvgPreset.BgShakeType` contains 30 entries. `GatherOptions` builds `BgShakeTypeKeys` from each first field; the editor dropdown is also populated from those preset rows. | [`AvgPreset.lua:886–2510`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPreset.lua#L886-L2510), [`AvgPreset.lua:7103–7105`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/AvgPreset.lua#L7103-L7105), [`AvgEditorCtrl.lua:359–361`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L359-L361) |
| Runtime | Loads/caches shake maps, chooses a target for indices 0–5, applies or stops an effect, then returns duration only when wait is true and duration >0. | [`Avg_4_TalkCtrl.lua:338–353`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L338-L353), [`Avg_4_TalkCtrl.lua:1267–1300`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua#L1267-L1300) |
| Editor | Parser and serializer use positions 1–4. Nil visualizer default is `{0,"none",0,false}`. | [`CmdInfo.lua:947–971`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/CmdInfo.lua#L947-L971) |
| Editor preview | Included in talk preview group D. Preview restores controller history and directly calls the Talk controller method with temporary values. | [`AvgEditorCtrl.lua:545–549`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L545-L549), [`AvgEditorCtrl.lua:1538–1573`](https://github.com/MakoStar/ss-lua/blob/3992508e999f96ea1bde3585d6a1c232d03a3d15/Lua/Game/UI/Avg/Editor/AvgEditorCtrl.lua#L1538-L1573) |
| Extracted editor form | Installed `AvgEditorUI` has target and shake dropdowns, duration input, and wait toggle in both command-config and full-parameter grids. This is structural evidence, not a screenshot or proof of source/build equivalence. | [`editor-prefab-forms.json`](../commands/editor-prefab-forms.json), [`sources.md`](../sources.md#source-registry) |

## Parameter and target mapping

| Position | Meaning | Declared default | Editor nil default |
|---:|---|---|---|
| 1 | Target dialogue surface, index 0–5 | 0 | 0 |
| 2 | `BgShakeType` preset key | empty string | `"none"` |
| 3 | Requested scheduler duration | 1 | 0 |
| 4 | Wait for the requested duration | true | false |

| Target index | Target key used by runtime | Editor option |
|---:|---|---|
| 0 | `shake_Talk` | `普通对话框` (ordinary dialogue box) |
| 1 | `shake_SayThink` | `主角说想` (protagonist say/think) |
| 2 | `shake_Dialog_1L` | `单人左` (one-character left) |
| 3 | `shake_Dialog_1R` | `单人右` (one-character right) |
| 4 | `shake_Dialog_2L` | `双人左` (two-character left) |
| 5 | `shake_Dialog_2R` | `双人右` (two-character right) |

The source preset keys are `none`, `stop`, `still`, `Xiao`, `Zhong`, `Da`, `1ZhenDong`, `xiaozhen`, `hengbo`, `loop`, `loopda`, `zongbo`, `chijing`, `jushou`, `zhenjing`, `youchupeng`, `zuochupeng`, `DaZhenDong`, `ChanDou`, `xingshi`, `niunie1`, `ChaoDaZhenDong`, `JingTouYaoHuang`, `XiaoLP`, `hengboLP`, `wind`, `loopLite`, `diantou`, `loopHeng`, and `yunxuan`. The checked-in [probe result](../tests/set-talk-shake-command-results.json) records the evaluated key list and hashes the preset source.

## Runtime branches and timing

`_LoadPresetShake` makes maps from the panel's `CharShakeType` and `BgShakeType` preset arrays. For a command, `SetTalkShake` maps target 0–5 to the six nodes above. If the target resolves, the preset key is neither nil nor `none`, and its mapped payload is a table, the controller calls `NovaAPI.DoShakeEffect(target, payload[1], payload[2], payload[3])`. The command does not pass parameter 3 to this API. The underlying NovaAPI implementation is not in the inspected Lua source, so the payload's animation units, interpolation, duration and pixel movement remain unknown.

`none` skips both effect APIs. Preset values such as `stop` and `still` are numeric rather than tables, so they reach `NovaAPI.StopShakeEffect`. An unrecognized non-`none` key also has no table payload and requests stop. An invalid target resolves to nil and calls neither API. In all cases the method then computes its scheduler result independently: return parameter 3 only if parameter 4 is true and parameter 3 is positive; otherwise return 0. Even a missing target or no-op preset can therefore return a positive wait duration when explicitly requested.

```mermaid
flowchart LR
    Row[Lua row: target, preset, duration, wait] --> Target[Resolve target index]
    Row --> Gate[Scheduler wait gate]
    Target -->|valid target + table preset| Do[DoShakeEffect target + first 3 payload entries]
    Target -->|valid target + non-table or unknown non-none key| Stop[StopShakeEffect target]
    Target -->|invalid target, none, or nil key| NoEffect[No effect API call]
    Gate -->|wait true and duration > 0| Wait[Return duration]
    Gate -->|otherwise| Continue[Return 0]
```

The command's `duration` is a scheduler wait request, not the shake effect's duration. In the scanned corpus every wait value is false, so all 6,159 rows take the nonblocking return path; the 25 rows with duration `1.0` still return 0. If a recreation wants to reproduce the actual motion, it must recover NovaAPI shake semantics or compare rendered game frames rather than treating parameter 3 as the effect duration.

## Corpus and fixture evidence

[`set-talk-shake-row-audit.json`](../tests/set-talk-shake-row-audit.json) parses all 3,356 pinned `_*/Config/*.lua` files without executing Lua and found 6,159 literal rows with four positional fields and no keyed fields. Target 0 appears 4,939 times and target 1 appears 1,220 times; indices 2–5 are supported by the source options/runtime but absent from this corpus. The corpus uses 18 distinct preset keys. Duration tokens are `0` (55 rows), `0.0` (6,079), and `1.0` (25). Wait is literal false in all 6,159 rows. Counts include repeated stories and localizations, not unique stories.

In the requested Fleeting Glimmers slice, table row 387 (source file line 4847) is `{0,"Xiao",0.0,false}` and is followed by a type-0 `SetTalk`; table row 608 (line 7803) is `{1,"Xiao",0.0,false}` and is followed by type-1 `SetTalk`. These source-order neighbors show coverage of the Talk and SayThink targets, not shake completion. The complete 635-row file has eight `SetTalkShake` rows. The 188-row English `DP_multi01.lua` commission story has none.

`tools/audit_story_command_rows.py` is reusable for arbitrary literal story files via repeated `--story PATH` options. `tools/check_set_talk_shake.py` executes the pinned preset loader, runtime method and editor methods with mocked effect/editor services. Its seven checks cover all six targets, preset forwarding, `none`, `stop`, `still`, unknown/nil keys, invalid target behavior, scheduler return, editor defaults, parser order and serialization. It does not execute NovaAPI animation or validate game pixels.

Reproduce the corpus audit and source probe:

```sh
/tmp/ss-unitypy/bin/python tools/audit_story_command_rows.py \
  --command SetTalkShake \
  --value-position 1 --value-position 2 \
  --value-position 3 --value-position 4 \
  --max-distinct-values 128 \
  --output research/tests/set-talk-shake-row-audit.json
/tmp/ss-unitypy/bin/python tools/check_set_talk_shake.py \
  --output research/tests/set-talk-shake-command-results.json
```

## Portable behavior and editor boundary

Represent this operation as a typed dialogue-surface target, a preset key or resolved preset payload, and a separate scheduler wait request. Runtime owns the story cursor and return value. A presentation adapter maps the logical target to its local dialogue surface and interprets the payload; do not pass Unity objects or MobX components into story semantics. Preserve the four source positions and versioned defaults in the editor document layer. The editor view model can show target/preset dropdowns, duration and wait controls in any UI while the parser/export code preserves original values. Keep the source's unknown-key stop branch visible as a diagnostic; do not silently normalize it to `none`.

## Open questions

- What does each `NovaAPI.DoShakeEffect` payload field mean, including units, loop timing and cancellation?
- Can the installed build's shake API and preset registry be matched to this pinned source?
- What screen-space movement do the six targets produce at 4:3, the authored 2:1 Talk-prefab reference, and 20:9?
- Do any editor paths validate unknown preset keys or target indices before runtime dispatch?

No 1:1 motion or installed-build equivalence claim follows from the Lua command probe or extracted editor hierarchy.

</details>
