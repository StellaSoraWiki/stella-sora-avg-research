# AVG editor UI and Lua round-trip research

## Scope and evidence

This note describes editor structure and behavior visible in the Lua source and the extracted Unity prefab hierarchy. Lua source is pinned to SRC-01 in [sources.md](../sources.md), repository commit `3992508e999f96ea1bde3585d6a1c232d03a3d15`. Asset evidence is from `/srv/StellaSora/Persistent_Store/AssetBundles/ui_avg.unity3d`; the existing extracted hierarchy exports are `assets/avgeditorui.hierarchy.json` and `assets/editor_settalk.hierarchy.json`. Their source bundle provenance and content are recorded in the exports. Source and installed bundle equivalence is unknown.

Hierarchy JSON captures GameObject names, transforms and component script names, but is not a rendered UI or full component serialization. Therefore the screen descriptions below are structural/behavioral; exact colors, text, fonts, sprite bindings, scaling and appearance remain unverified. The existing export reports 5,199 GameObjects for `AvgEditorUI` and 63 for SetTalk.

## Screen map

`AvgEditorPanel.lua` loads the ordinary AVG stage, character, transition, talk, menu and choice controllers alongside `AvgEditorUI.prefab` and `AvgEditorQuickPreview.prefab`. This places the editor inside the same presentation controllers used by the AVG player, while maintaining editor-specific controllers and preview UI.

`AvgEditorCtrl.lua` maps the principal roots as `goMain`, `goPreview`, and `goCmdConfig`, with additional roots for full command parameters, add/delete dialogs, shake editing and audio volume. Root switching is implemented in the controller; exact visual arrangement is not recoverable from the current hierarchy export alone.

| Screen/area | Observed controls and behavior | Evidence |
|---|---|---|
| Main/story selection | Story/config name field; edit and refresh buttons; add-story field/button; resolution and text/voice language dropdowns; player name/gender controls; condition/if-true data inputs; preview start command ID; BGM toggle. | `AvgEditorCtrl.lua` `_mapNodeConfig` lines 13–62; handlers `OnBtnClick_EditST`, `OnBtnClick_RefreshST`, `OnBtnClick_PreviewAvgST`. |
| Story preview | Launches `StoryDialog_DialogStart` with story ID, text language, voice language and optional starting command ID. Some story prefixes show a group ID selector first. | `OnBtnClick_PreviewAvgST` lines 773–790. |
| Command list | Looping scroll view with numbered rows, selected toggle, command color, and a command-specific visualized row. Selecting a row invokes quick preview. | `CreateCmdIns`, `OnRefreshGrid`, `OnGridBtnClick` lines 1183–1263. |
| Add command | Dialog contains six category layouts: BG, Char, Talk, Choice, Audio, Other; add and close controls. Selected command is inserted after the current row (or as first command in an empty list). | `_mapNodeConfig` entries `layoutCmd_*`; `OnBtnClick_AddCmd` lines 1463–1513. |
| Edit command | Supported command is opened in a command-specific form. Preview applies temporary parameters; confirm writes the temporary parameter table into the selected command; back restores editor presentation state and returns to list. | `OnBtnClick_VisualizedEditCmd`, `OnBtnClick_Preview`, `OnBtnClick_Confirm`, `OnBtnClick_BackToList` lines 1407–1461, 1538–1600. |
| Other tools | Shake editor has three-axis position/rotation inputs, period/count, bidirectional/damping toggles, loop, preview and text import/export fields. Audio editor has BGM/audio IDs, play buttons, BGM volume slider/input/apply, group ID selector and auto-adjust control. | `_mapNodeConfig` shake/audio entries; `OnBtnClick_Output` and `OnBtnClick_Input` around lines 935–1150. |

The SetTalk command prefab is concretely identified in `editor_settalk.hierarchy.json`: root has `HorizontalLayoutGroup` and `AvgEditorParseCmd`; descendant names include `dd_Type`, `input_AvgCharId`, `multiLan`, `dd_ClearType` and `goVoice`. These identify a type selector, character ID input, language-specific inputs, clear type and voice area, but do not by themselves establish field semantics or appearance.

## Command editing and preview behavior

On entering edit mode, the selected story config is required as a Lua module, then its command sequence populates the looping command list. A positive jump-to command ID can move selection to that row. Rows display `id:<1-based index>` and activate a matching command form when one exists.

Opening visual edit copies the selected command parameters into `tbTempCmdParam`; it locates a form named after the command and populates it through `CmdInfo.VisualizedCmd_<Command>`. The button path refuses commands not found in the editor's six command groups, so visual form coverage is not necessarily identical to runtime command coverage. Form value changes are synchronized by `OnValueChanged` (further field-by-field mapping is command-specific in `CmdInfo.lua`).

Command preview kills active DOTween animations, restores stage/character/transition/talk/menu state from editor history, and dispatches the command method on the controller selected by its group. Choice preview restores choice state separately. Confirm replaces the stored command `param` with the temporary table. Back kills tweens, restores all relevant controllers, discards temporary params and exits edit mode. Row selection separately calls `AvgEditorQuickPreview:SetQuickPreview`.

Add inserts the selected command at current index + 2 in Lua's 1-based array, which is immediately after the selected row; an empty list permits insertion at index 1. Delete removes the selected row. Move-up/down swap adjacent entries and refresh the list. These operations change in-memory `tbAvgCfg`; the save button is a distinct action.

## Lua import/export and round-trip limits

**Import/edit:** `CreateCmdIns` clears `package.loaded` for the module, then `require`s `self.sRequireAvgCfgPath .. storyId` into `tbAvgCfg`. This is Lua module evaluation, not a textual parser or a general Lua AST-preserving editor. Existing command serialization conventions are interpreted by command-specific editor routines.

**Export:** Save targets `self.sWriteFileAvgCfgPath .. storyId .. ".lua"`. `SAVE_AVG_CONFIG` walks commands in order and calls `CmdInfo.TbDataToCfgStr_<Command>` when implemented. It normalizes the literal string `"nil"` to `nil`, prefixes the first emitted command with `return {`, appends `}`, then writes UTF-8 without BOM using .NET `FileStream`/`StreamWriter`. If there are no commands, it writes `return {` and `}`. Commands without a matching serializer are skipped by this loop.

This establishes a semantic command-data round-trip for supported serializers, not byte-for-byte source preservation. Formatting and comments are generated anew; unknown commands without serializers may be omitted. Escaping, nil representation, ordering guarantees of each command's parameter fields, malformed-file handling, overwrite safeguards and save/reload success have not been experimentally verified. No actual import-edit-export fixture comparison or running-game screenshot was available in this pass.

## Open questions

- Extract all command prefab names and reconcile visual forms and serializers with runtime command dispatch.
- Inspect complete serialized UI component properties, sprite/font references and dependencies to reconstruct actual screen layout.
- Run a controlled source fixture through import, no-op save, re-import, and semantic diff; include strings with quotes, Unicode, backslashes, nils and unknown commands.
- Record installed bundle hash/build and compare UI structure with the source checkout and a live game/editor capture.
- Trace exact paths and handling for newly created story IDs, add/delete dialogs and special story group selection.
