# Architecture research

Goal: platform-neutral specification for story data, command semantics, state, scheduling, timing, input, audio cues and editor operations. Adapters supply rendering, assets, audio, clock, input and persistence. React/MobX is one target; Roblox is another possible port. Equivalent output requires equivalent rendering and animation semantics, not merely a shared data model.

Import/export must preserve command order, positional arguments, nil holes, values and unknown commands or fields. Syntax and round-trip guarantees need validation against the actual Lua files and writer. Keep the raw representation until semantics are verified. Unknown commands must not be silently discarded.

Concurrency, blocking, stage state, transitions, animations, typography, sound and UI layout remain research questions. Do not assume all commands block or that independent renderers automatically match Unity. Editor views and viewer views should be replaceable without changing low-level story behavior.

The source also has a separate bubble-dialogue player and entry point for `BB` stories, rather than routing every story through `AvgPanel`. It selects groups and handles `SetBubble`/`SetBubbleUIType` differently from the main player. See [bubble-player.md](specifications/bubble-player.md). Shared story data should not be confused with a single universal execution path.
