# Choice target preprocessing and reproducible index

The main player builds separate target maps for four kinds of choice from its selected execution table. This records *static target indexing*, not all runtime behavior of those choices. Source: pinned `MakoStar/ss-lua` commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`, `Lua/Game/UI/Avg/AvgPanel.lua:309–495,846–919`.

| Family | Start marker | Option target marker | End marker | Target map has begin ordinal? |
|---|---|---|---|---|
| Ordinary | `SetChoiceBegin` | `SetChoiceJumpTo` | `SetChoiceEnd` | Yes |
| Phone message | `SetPhoneMsgChoiceBegin` | `SetPhoneMsgChoiceJumpTo` | `SetPhoneMsgChoiceEnd` | Yes |
| Major | `SetMajorChoice` | `SetMajorChoiceJumpTo` | `SetMajorChoiceEnd` | No |
| Personality | `SetPersonalityChoice` | `SetPersonalityChoiceJumpTo` | `SetPersonalityChoiceEnd` | No |

After optional group selection, preprocessing scans the resulting sequence in `ipairs` order and **stops at the first `End`**, recording its one-based execution ordinal. It does not index later rows, even if the group selector included them. Every family keys its groups by parameter 1; target markers key their option mapping by parameter 2, without type conversion. Encountering a group for the first time creates an entry with end ordinal 0, empty target map, and, for ordinary and phone, begin ordinal 0. Start and end markers overwrite their respective ordinals; repeated target keys overwrite the earlier ordinal. Major and personality start markers create entries without recording their own ordinal.

Numeric and string keys are distinct Lua keys. At execution, ordinary and phone target selection convert the option index to a string, while major and personality selection use the passed option index directly. The phone end operation stringifies the group ID, whereas phone selection uses the supplied group ID as-is. A portable implementation must preserve these distinctions instead of converting all IDs to JSON object keys.

The source resets the phone map on each successful load. It creates the ordinary, major and personality maps only when absent, including their per-story submaps. A controlled test reusing a panel and story ID confirms an old ordinary group remains after a second load while an old phone group is cleared. This is source-method behavior, not proof of how often normal application lifecycle reuses panels.

## Tool and test

`tools/choice_targets.py` produces a deterministic, typed JSON representation for the four families, preserving group and option key types. It reports ordinals in the group-filtered **execution view**. Its optional filtering executes the original `ParseGroup`; the actual target index is a separate Python implementation. It constructs the equivalent of a **fresh panel**, not the potentially retained state of a reused one. This is a static index, not a reachability graph, proof that a branch is playable, or a replacement for the source-preserving editor document. Nil, table-valued or other unsupported keys fail explicitly.

The inputs are evaluated as Lua code via Lupa and must be trusted; an empty Lua environment is not a resource sandbox. For example:

```sh
/tmp/ss-unitypy/bin/python tools/choice_targets.py \
  /tmp/ss-lua-research/Lua/Game/UI/Avg/_en/Config/STsp_13_02.lua \
  --output research/stories/choice-fixture-targets.json
/tmp/ss-unitypy/bin/python tools/check_choice_targets.py \
  --output research/tests/choice-target-results.json
```

The [sample output](../stories/choice-fixture-targets.json) identifies ordinary group `"1"`, begin row 183, option `"1"` target row 184, end row 185, and first story `End` row 627. The [comparison results](../tests/choice-target-results.json) show the four independent maps and first-End index matched the original `RequireAndPreProcAvgConfig` on all 3,356 localized config files in the checked glob, using a fresh stubbed panel each time; 1,250 files had at least one indexed choice group. Those counts include localizations, not unique stories. Synthetic tests additionally cover mixed string/numeric option keys, a duplicate target, rows after `End`, all four families, and panel reuse. Four filtered commission cases are also compared to the original preprocessing. The corpus comparison does not validate every possible Lua input, visual rendering, branch execution or installed-build equivalence.
