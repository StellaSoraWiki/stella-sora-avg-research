# Commission dialogue rendering fixture

Goal: faithfully render a two-character commission-completion conversation and test editor/runtime compatibility. This is an additional target alongside the Fleeting Glimmers demo.

## Fixture

- Source: `Lua/Game/UI/Avg/_en/Config/DP_multi01.lua`, group ID `1`, in MakoStar/ss-lua commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`.
- Characters: `avg1_103` = Amber; `avg1_111` = Iris (see `_en/Preset/AvgCharacter.lua`).
- Group `1` content lies after the first `SetGroupId` and before the next marker, but that is not the complete selection rule. The original selector scans the entire source and retains `End` even outside the matched group. For this file it produces source rows 2–10 and 188. See the tested [group-selection specification](../specifications/group-selection.md); do not physically trim the original document.
- Sequence includes `SetCharL2D` on both sides, `SetTalk` types 6 and 7, an exclamation emoji, `presents_a` animation and happy emoji. Source parameters are authoritative.
- The actual commission result uses `DispatchResultCtrl:OpenAvgPerformance`, retrieves `AgentSpecialPerformance` and calls `StoryDialog_DialogStart` with `data.Avg` and `data.AVGGroupId`. Installed performance ID 90101 selects this group. Eligibility depends on the team and a special reward. `AvgPanel:ParseGroup` selects matching DP groups; the special `PLAY_ALL_PLAY_ALL` mode selects all groups.

## Reward selection and playback lifecycle

The [installed table join](../tests/dispatch-groups.json) decodes the installed agentspecialperformance.bytes file with SRC-01 Lua/Game/CodeGen/table.pb, then executes the pinned AvgPanel.ParseGroup for each record. All 108 distinct story and group pairs yielded dialogue and exactly the expected set of SetCharL2D actor IDs. Seventy-eight records require one character, 28 require two and two require three. Required team size does not establish simultaneous screen occupancy. The observed table header contains 0.1.0.2. This value alone does not identify the game version.

Record 90101 at byte offset 2651 requires IDs 103 and 111, carries weight 150, and routes to DP_multi01 group "1". In SRC-01 Lua/GameCore/Data/DataClass/DispatchData.lua lines 285–319 and 503–520, each special reward item triggers a separate selection. Every required character must be in the dispatched team. Extra team members are allowed. Accumulate eligible weights, draw an integer from 1 through their sum and choose the first cumulative weight meeting or exceeding it. Preserve table order for exact replay, or record the selected performance ID when order is unknown. The source draws before its empty-list fallback, so handling a zero total requires engine verification.

The probe exercises the original selector with controlled table iteration and all 350 possible rolls for team [103,111]. The joint scene occupies 150 tickets and performances 10301, 10302, 11101 and 11102 occupy 50 each. With uniform draws this is a 3/7 conditional chance of the joint scene per selection. Reward occurrence and team composition are independent inputs. Adding character 112 also makes the three-person performance 90104 eligible, changing the distribution.

SRC-01 Lua/Game/UI/Dispatch/DispatchResultCtrl.lua lines 47–61, 133–143 and 203–217 establish the surrounding presentation. With a nonempty queue, the panel schedules the first performance after two seconds. Each start requests an input block, plays ui_dispatch_message, then emits StoryDialog_DialogStart with the story and group. On dialogue end it waits 0.5 seconds before opening ReceivePropsTips for that item. Only the tips callback increments the index and tries the next performance. Exhaustion emits DispatchAvgEnd. Keep reward selection, queue progression and story scheduling separate. A deterministic fixture may enter directly by performance ID while recording which panel events were bypassed.

Reproduce using the trusted pinned checkout and installed table. The probe checks record IDs, full byte consumption, group membership and actor identity. The original timer and reward UI are outside this probe.

```sh
uv run --no-project --with protobuf==7.37.1 --with lupa==2.9 python tools/dispatch_performances.py /tmp/ss-lua-research /srv/StellaSora/Persistent_Store/Tables/dataUnpack/bin/agentspecialperformance.bytes research/tests/dispatch-groups.json --team 103 111
```

[Isolated character playback](../visuals/commission-live2d/README.md) verifies the model and motion asset path. See the [character specification](../specifications/character-live2d.md) for the editor, transitions and installed clip-name discrepancies.

## Acceptance checks

1. Import and export the full Lua story without losing any groups, unknown fields, positional values or Unicode; compare parsed semantics and exercise original loading where feasible.
2. Select group `1` through the same group-selection semantics; check command order, dialogue, character IDs and that group `2` does not display.
3. Recover Live2D assets, pose/position, animation, emoji, text/voice timing, and the left/right type 6/7 UI from the original assets and controllers. Do not substitute static portraits as faithful output.
4. Render the complete selected conversation as a video, with a deterministic playback mode and documented locale, resolution and timing. Compare frames, animation, audio and transitions against a matching in-game capture; report observed differences and unknowns. No faithful video or reference capture is available yet.
5. Keep group selection, story execution, timing and state independent of presentation so React/MobX or another platform can render the same trace. Lua compatibility and visual correctness are separate checks.
