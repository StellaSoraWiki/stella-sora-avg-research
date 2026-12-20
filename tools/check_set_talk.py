#!/usr/bin/env python3
"""Probe SetTalk schema, editor mapping, and selected original controller paths."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from lupa import LuaRuntime

SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def lua_list(table):
    return [table[index] for index in range(1, len(table) + 1)]


def parameter_indices(source, name="tbParam"):
    return sorted({int(value) for value in re.findall(rf"\b{name}\[(\d+)\]", source)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    repo = args.repo.resolve()
    commit = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if commit != SOURCE_COMMIT:
        raise SystemExit(f"expected source commit {SOURCE_COMMIT}, got {commit}")

    avg = repo / "Lua/Game/UI/Avg"
    paths = {
        "definition": avg / "AvgCmdDefine.lua",
        "enum": avg / "AvgCmdEnum.lua",
        "options": avg / "AvgCmdParamOptionDefine.lua",
        "runtime": avg / "Avg_4_TalkCtrl.lua",
        "editor": avg / "Editor/CmdInfo.lua",
        "utils": repo / "Lua/utils.lua",
    }
    raw = {name: path.read_bytes() for name, path in paths.items()}
    source = {name: data.decode("utf-8-sig") for name, data in raw.items()}

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end")
    lua.globals().ENUM = lua.execute(source["enum"])
    lua.globals().OPTIONS = lua.execute(source["options"])
    lua.execute('''
      function require(name)
        if name == "Game.UI.Avg.AvgCmdEnum" then return ENUM end
        if name == "Game.UI.Avg.AvgCmdParamOptionDefine" then return OPTIONS end
        error(name)
      end
    ''')
    definitions, _ = lua.execute(source["definition"])
    definition = definitions["SetTalk"]
    editor_methods = {
        role: method(source["editor"], f"function CmdInfo.{role}_SetTalk(")
        for role in ("VisualizedCmd", "TbDataToCfgStr", "ParseParam")
    }
    runtime = source["runtime"]
    clear_method = method(runtime, "function Avg_4_TalkCtrl:OnBtnClick_GoOn(")
    paragraph_method = method(runtime, "function Avg_4_TalkCtrl:_ProcParagraph(")
    talk_start = runtime.index("function Avg_4_TalkCtrl:SetTalk(tbParam)")
    talk_guard_end = runtime.index("  self.nClearType = tbParam[4]", talk_start)
    talk_guard = runtime[talk_start:talk_guard_end] + '''
  return {type=nType, content=sContent}
end
'''
    subtitle_start = runtime.index("    local nDuration = CalcTextAnimDuration(sContent, self._panel.nCurLanguageIdx)", talk_start)
    subtitle_end = runtime.index('    table.insert(self.tbPage, {sContent, "Subtitle"})', subtitle_start)
    subtitle_marker = runtime[subtitle_start:subtitle_end] + '''
  return {duration=nDuration, content=sContent, special=self.bExParagraph}
'''
    enquotes = method(source["utils"], "function Avg_ProcEnquotes(")

    lua.execute('''
      CmdInfo={}; Avg_4_TalkCtrl={}
      SwitchMultiLanInput=function() end
      Avg_ProcEnquotes=nil
      visual_calls={}
      function make_editor_ctrl()
        local c={}
        function c:SetDDIndex(_,name,value) visual_calls[#visual_calls+1]={"dd",name,value} end
        function c:SetAvgCharId(_,value) visual_calls[#visual_calls+1]={"actor",value} end
        function c:SetInputTalkContent(_,name,value) visual_calls[#visual_calls+1]={"text",name,value} end
        function c:SetAvgTalkVoice(_,name,wait) visual_calls[#visual_calls+1]={"voice",name,wait} end
        return c
      end
      local active
      local tr={Find=function(_,name)
        if name=="input_AvgCharId" then
          return {gameObject={SetActive=function(_,value) active=value end}}
        end
        return {}
      end}
      function visualized(param)
        visual_calls={}; active=nil
        local result=CmdInfo.VisualizedCmd_SetTalk(make_editor_ctrl(),tr,param)
        return {result=result,calls=visual_calls,actor_visible=active}
      end
      function parsed(kind)
        local c={}
        function c:GetDDIndex(_,name) return name=="dd_Type" and kind or 1 end
        function c:GetAvgCharId() return "avg1_103" end
        function c:GetInputTalkContent(_,name) return ({["multiLan/CnF"]="cnf",["multiLan/CnM"]="cnm",["multiLan/JpF"]="jpf",["multiLan/JpM"]="jpm"})[name] end
        function c:GetAvgTalkVoice() return "voice-clip",true end
        local visible
        local p={}
        local tr2={Find=function(_,name) return {gameObject={SetActive=function(_,value) visible=value end}} end}
        CmdInfo.ParseParam_SetTalk(c,tr2,p)
        return {param=p,actor_visible=visible}
      end
    ''')
    lua.execute(enquotes)
    for text in editor_methods.values():
        lua.execute(text)

    editor_result = lua.execute('''
      local function check(ok,label) assert(ok,label) end
      local cases={}
      local defaults=CmdInfo.VisualizedCmd_SetTalk({}, {}, nil)
      check(#defaults==9 and defaults[1]==0 and defaults[2]=="avg3_100" and defaults[4]==1 and defaults[6]==false,
        "nil visualizer default has nine values and actor avg3_100")
      cases[#cases+1]="nil editor visualizer supplies nine fields"

      local p={6,"avg1_103","en-f",0,"voice-id",true,"cn-m","jp-f","jp-m"}
      local shown=visualized(p)
      check(shown.actor_visible==true,"two-character dialog keeps actor input visible")
      local seen={}
      for _,call in ipairs(shown.calls) do
        if call[1]=="text" then seen[call[2]]=call[3] end
      end
      check(seen["multiLan/CnF"]=="en-f" and seen["multiLan/CnM"]=="cn-m" and
            seen["multiLan/JpF"]=="jp-f" and seen["multiLan/JpM"]=="jp-m","visualizer maps all four language fields")
      cases[#cases+1]="visualizer maps four language text positions and actor visibility"

      local parsed6=parsed(6)
      check(#parsed6.param==9 and parsed6.param[1]==6 and parsed6.param[2]=="avg1_103" and
            parsed6.param[3]=="cnf" and parsed6.param[4]==1 and parsed6.param[5]=="voice-clip" and
            parsed6.param[6]==true and parsed6.param[7]=="cnm" and parsed6.param[8]=="jpf" and parsed6.param[9]=="jpm",
            "editor parser maps nine positional fields")
      check(parsed6.actor_visible==true,"type 6 keeps actor input visible")
      local center=parsed(8)
      check(center.actor_visible==false and center.param[2]=="0","type 8 hides and overwrites actor ID")
      local fullscreen=parsed(10)
      check(fullscreen.actor_visible==false and fullscreen.param[2]=="0","type 10 hides and overwrites actor ID")
      cases[#cases+1]="parser writes nine fields and forces hidden type 8/10 actor IDs to zero"

      local quoteParam={0,"avg3_100",[=[hello "quoted"]=],0,[=[voice"broken]=],false,"","", ""}
      local serialized=CmdInfo.TbDataToCfgStr_SetTalk({},quoteParam)
      local escaped=string.char(92)..'"quoted'..string.char(92)..'"'
      check(string.find(serialized,escaped,1,true)~=nil,"text quote is escaped through Avg_ProcEnquotes")
      local normalized=string.gsub(serialized,"[,]$","")
      check(load("return "..normalized)==nil,"voice quote is not escaped by this serializer")
      cases[#cases+1]="serializer escapes text but inserts voice name without escaping"

      return {cases=cases,defaults=defaults,serialized_with_quote=serialized}
    ''')

    lua.execute(talk_guard)
    lua.execute('''
      function subtitle_case(content)
        local sContent=content
        local self={sAutoParagraphSignal="==A(.+)==",sNone="",_panel={nCurLanguageIdx=1}}
        CalcTextAnimDuration=function() return 3.75 end
''' + subtitle_marker + "end\n")
    lua.execute(clear_method)
    lua.execute(paragraph_method)
    runtime_result = lua.execute('''
      function AdjustMainRoleAvgCharId(s) return s end
      function ProcAvgTextContentFallback(_,_,_,a,b,c,d) return a or b or c or d or "" end
      function ProcAvgTextContent(s) return s end
      AllEnum={AvgLogType={Talk="Talk",Thought="Thought",Voiceover="Voiceover"}}
      NovaAPI={SetText_RubyTMP=function() end}
      local center={SetActive=function() end}
      function marker_case(kind)
        local c={_panel={sTxtLan="EN",sVoLan="JP",bIsPlayerMale=false,nCurLanguageIdx=1},
          _mapNode={imgContentBg_Center=center},sAutoParagraphSignal="==A(.+)==",
          sCenterBgOff="==Off==",sNone="",tbLogData={},
          _CheckLogBtnForceDisable=function() end}
        local result=Avg_4_TalkCtrl.SetTalk(c,{kind,"avg1_103","==A1.25==",1,"",false,"","", ""})
        return result.content
      end
      function make_clear_case(clearType)
        local c={nClearType=clearType,tbPage={{"line","Paragraph"}},nPageIndex=1,
          bInL2DTalk=false,bNeedWaitVoiceFinish=false,bIsAutoPlaying=false,
          _mapNode={rubyTMP_ContentElement={}},sNone="",clearCount=0,nextCount=0}
        function c:GetPanelId() return PanelId.AvgST end
        function c:_ProcAlphaCombine() end
        function c:_SetWaitingVisible() end
        function c:_SetBtnEnable() end
        function c:_SetScrollable() end
        function c:_ClearTalk() self.clearCount=self.clearCount+1 end
        function c:_PlayPageSound() end
        function c:_RunNextCmd() self.nextCount=self.nextCount+1 end
        Avg_4_TalkCtrl.OnBtnClick_GoOn(c)
        return {clear=c.clearCount,next=c.nextCount}
      end
      function make_auto_case(content)
        local calls={}
        local c={tbPage={{content,"Paragraph"}},nPageIndex=1,sNone="",
          sAutoParagraphSignal="==A(.+)==",_mapNode={},_SetScrollable=function() end}
        function c:_ParagraphDoneEx() end
        function c:_ParagraphDone() end
        local seq={}
        function seq:Append(value) calls[#calls+1]={"append"}; return self end
        function seq:AppendInterval(value) calls[#calls+1]={"interval",value}; return self end
        function seq:AppendCallback(value)
          local kind=value==c._ParagraphDoneEx and "ex" or value==c._ParagraphDone and "normal" or "other"
          calls[#calls+1]={"callback",kind}; return self
        end
        function seq:SetUpdate(value) calls[#calls+1]={"update",value}; return self end
        local tween={}
        function tween:SetUpdate(value) calls[#calls+1]={"tween_update",value}; return self end
        local rt={}
        function rt:DOAnchorPosX(value,duration) calls[#calls+1]={"anchor",value,duration}; return tween end
        c._mapNode={rtRubyTMP=rt,rubyTMP_ContentElement={}}
        DOTween={Sequence=function() return seq end}
        Vector2=function(x,y) return {x=x,y=y} end
        dotween_callback_handler=function(_,fn) return fn end
        NovaAPI={SetText_RubyTMP=function() end}
        Avg_4_TalkCtrl._ProcParagraph(c,nil)
        return {page=c.tbPage[1][1],special=c.bExParagraph==true,calls=calls}
      end
      PanelId={AvgST="story"}
      local results={}
      results.type3=marker_case(3)
      results.type8=marker_case(8)
      results.type10=marker_case(10)
      results.subtitle=subtitle_case("==A2.75==")
      results.clear0=make_clear_case(0)
      results.clear1=make_clear_case(1)
      results.autoPositive=make_auto_case("<alpha=#FF>line==A1.25==")
      results.autoNegative=make_auto_case("<alpha=#FF>line==A-0.4==")
      return results
    ''')

    def list_calls(calls):
        return [lua_list(calls[index]) for index in range(1, len(calls) + 1)]

    type_options = lua_list(lua.globals().OPTIONS["TalkType"])
    clear_options = lua_list(lua.globals().OPTIONS["ClrPageType"])
    wait_audio_options = lua_list(lua.globals().OPTIONS["WaitAudioDone"])
    defaults = lua_list(editor_result["defaults"])
    cases = lua_list(editor_result["cases"])
    assert len(definition["param"]) == 6
    assert len(type_options) == 12
    assert len(clear_options) == 2
    assert runtime_result["type3"] == "error: AutoParagraphSignal"
    assert runtime_result["type8"] == "==A1.25=="
    assert runtime_result["type10"] == "==A1.25=="
    assert runtime_result["subtitle"]["duration"] == 2.75
    assert runtime_result["subtitle"]["content"] == ""
    assert runtime_result["subtitle"]["special"] is True
    assert runtime_result["clear0"]["clear"] == 1 and runtime_result["clear1"]["clear"] == 0
    assert runtime_result["autoPositive"]["page"] == "line" and runtime_result["autoPositive"]["special"] is True
    assert runtime_result["autoNegative"]["page"] == "line" and runtime_result["autoNegative"]["special"] is False
    positive_calls = list_calls(runtime_result["autoPositive"]["calls"])
    negative_calls = list_calls(runtime_result["autoNegative"]["calls"])
    assert [call for call in positive_calls if call[0] == "interval"] == [["interval", 1.25]]
    assert [call for call in positive_calls if call[0] == "callback"] == [["callback", "ex"]]
    assert [call for call in negative_calls if call[0] == "interval"] == [["interval", 0.4]]
    assert [call for call in negative_calls if call[0] == "callback"] == [["callback", "normal"]]
    cases.extend([
        "type 3 rejects the auto-paragraph marker while type 8 parses and type 10 preserves it for its page path",
        "type 8 subtitle logic parses its marker into a duration and strips it",
        "clear-page runtime clears at index 0 and retains at index 1",
        "original paragraph method strips fullscreen alpha and marker, then schedules positive or negative timing paths",
    ])

    runtime_methods = {
        "SetTalk": method(runtime, "function Avg_4_TalkCtrl:SetTalk("),
        "OnBtnClick_GoOn": clear_method,
        "_ProcParagraph": paragraph_method,
    }
    return_count = runtime_methods["SetTalk"].count("return -1")
    assert return_count == 2
    cases.append("SetTalk source contains separate editor and player returns of -1")
    result = {
        "schema": "set-talk-source-probe-v1",
        "source_commit": commit,
        "source_sha256": {name: hashlib.sha256(data).hexdigest() for name, data in raw.items()},
        "lua_version": lua.eval("_VERSION"),
        "declaration_field_count": len(definition["param"]),
        "declaration_defaults": [definition["param"][i][2] for i in range(1, len(definition["param"]) + 1)],
        "editor_default_values": defaults,
        "talk_type_options": type_options,
        "clear_page_options": clear_options,
        "wait_audio_options": wait_audio_options,
        "runtime_parameter_indices": parameter_indices(runtime_methods["SetTalk"]),
        "editor_parser_parameter_indices": parameter_indices(editor_methods["ParseParam"]),
        "editor_serializer_parameter_indices": parameter_indices(editor_methods["TbDataToCfgStr"]),
        "editor_visualizer_parameter_indices": parameter_indices(editor_methods["VisualizedCmd"], "param"),
        "editor_serialized_quote_case": editor_result["serialized_with_quote"],
        "set_talk_source_return_minus_one_count": return_count,
        "clear_page_runtime_cases": {
            "parameter_4_zero": {"clear_calls": runtime_result["clear0"]["clear"], "next_calls": runtime_result["clear0"]["next"]},
            "parameter_4_one": {"clear_calls": runtime_result["clear1"]["clear"], "next_calls": runtime_result["clear1"]["next"]},
        },
        "auto_marker_cases": {
            "type_3_content": runtime_result["type3"],
            "type_8_content_before_subtitle_parse": runtime_result["type8"],
            "type_10_content_before_page_parse": runtime_result["type10"],
            "type_8_subtitle": {"duration": runtime_result["subtitle"]["duration"], "content": runtime_result["subtitle"]["content"], "special": runtime_result["subtitle"]["special"]},
            "type_10_positive_synthetic_page": {"page": runtime_result["autoPositive"]["page"], "special": runtime_result["autoPositive"]["special"], "calls": list_calls(runtime_result["autoPositive"]["calls"])},
            "type_10_negative_synthetic_page": {"page": runtime_result["autoNegative"]["page"], "special": runtime_result["autoNegative"]["special"], "calls": list_calls(runtime_result["autoNegative"]["calls"])},
        },
        "cases": cases,
        "limits": [
            "Original declaration, editor helpers, initial SetTalk content guard, OnBtnClick_GoOn clear decision, and _ProcParagraph marker path run under Lua 5.5 with stubs.",
            "Other SetTalk presentation routes are covered by tools/map_talk_modes.py; text fallback and ordinary page splitting have separate probes.",
            "No Unity UI interaction, Wwise playback, animation rendering, actual host dropdown indexing, installed-build equivalence, or game pixels are established.",
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print(f"cases={len(cases)} declaration_fields=6 editor_fields=9 talk_types={len(type_options)}")


if __name__ == "__main__":
    main()
