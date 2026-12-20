#!/usr/bin/env python3
"""Probe selected phone command behavior from pinned Lua with lightweight host stubs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime


REPO = Path("/tmp/ss-lua-research")
SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def method(source, name):
    start = source.index(f"function Avg_5_PhoneCtrl:{name}(")
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=REPO)
    args = parser.parse_args()
    source_commit = subprocess.check_output(["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True).strip()
    if source_commit != SOURCE_COMMIT:
        raise SystemExit(f"expected source commit {SOURCE_COMMIT}, got {source_commit}")
    source_path = args.repo / "Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua"
    source_bytes = source_path.read_bytes()
    source = source_bytes.decode("utf-8-sig")
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute("""
      Avg_5_PhoneCtrl = {}
      SelectType = {PhoneGoOn=1, ThinkingGoOn=2}
      AllEnum = {
        PhoneMsgType={ReceiveMsg=0, ReplyMsg=1, ReplyChoiceMgs=2, ReceiveImgMsg=3,
          ReplyImgMsg=4, SystemMsg=5},
        AvgLogType={PhoneMsg=7, Voiceover=8}
      }
      EventId = {AvgMarkLog='markLog'}
      PanelId={AvgST=1}
      choice_selection_top=10
      choice_selection_bottom=20
      choice_selection_input=30
      choice_head_offset=40
      choice_img_diff=5
      choice_selection_space=7
      function IsStartsWith(text, prefix) return string.sub(text, 1, #prefix) == prefix end
      events = {}
      sounds = {}
      function EventManager_Hit(id, data) table.insert(events, {id=id, data=data}) end
      EventManager = {Hit=EventManager_Hit}
      WwiseAudioMgr = {PostEvent=function(self, name) table.insert(sounds, name) end}
      function delChildren(_) end
      function AdjustMainRoleAvgCharId(id) return id or 'main' end
      function ProcAvgTextContentFallback(_, _, _, text) return text end
      function ProcAvgTextContent(text) return text end
      function make_controller()
        local c={RecordMsg=false, curContactsId='contact', tbMsgData={}, tbGridHeight={},
          tbChoiceDecision={}, tbLogData={}, _panel={sVoLan='en', bIsPlayerMale=false, nCurLanguageIdx=1},
          _mapNode={trContent={}, animMainRole={SetTrigger=function(self, v) self.trigger=v end},
            goMask={SetActive=function(self, v) self.active=v end}}, actions={}}
        c.tbMsgData.contact={}
        c.tbGridHeight.contact={}
        function c:ResetGamepadUI() table.insert(self.actions, 'resetGamepad') end
        function c:SetPhoneContacts(id) self.lastContact=id end
        function c:_PlayPhoneInOutAnim(v) table.insert(self.actions, v and 'phoneIn' or 'phoneOut') end
        function c:_PlayPhoneHorizontalMove(v) table.insert(self.actions, v and 'left' or 'center') end
        function c:_SetReplyInputField(v, delay) table.insert(self.actions, {reply=v, delay=delay}) end
        function c:_PlayPhoneScaleMove(v) table.insert(self.actions, v and 'small' or 'normal') end
        function c:_SetBtnEnable(v) table.insert(self.actions, {button=v}) end
        function c:SetSelectType(v) self.selectType=v end
        function c:SelectUI() self.selected=true end
        function c:_CalcGridHeight(_) return 88 end
        function c:_CalcMsgGridHeight(_) return 42 end
        function c:_CalcChoiceHeight(text) return #text * 10 end
        function c:_RefreshLoopSV() self.refreshed=(self.refreshed or 0)+1 end
        function c:AddTimer(_, interval, callback)
          self.timer={interval=interval, callback=callback}
          return self.timer
        end
        function c:GetPngSprite(_) return {rect={width=320, height=180}} end
        function c:GetPanelId() return PanelId.AvgST end
        function c._panel:SetPhoneMsgChoiceEnd(group) c.endedChoice=group end
        return c
      end
      CONST_WIDTH=320
      NovaAPI={DOText_RubyTMP=function(_, text, duration)
        textAnimation={text=text, duration=duration}
        return {SetUpdate=function(self, value) self.update=value; return self end}
      end, SetScreenSleepTimeout=function(value) sleepTimeout=value end}
    """)
    for name in ("SetPhone", "SetPhoneMsg", "SetPhoneThinking"):
        lua.execute(method(source, name))
    for name in ("SetPhoneMsgChoiceBegin", "SetPhoneMsgChoiceJumpTo", "SetPhoneMsgChoiceEnd"):
        lua.execute(method(source, name))

    results = lua.execute("""
      local out={}
      local function assertEqual(actual, expected, label)
        assert(actual == expected, label .. ': got ' .. tostring(actual) .. ', expected ' .. tostring(expected))
      end

      local c=make_controller()
      c.tbMsgData.contact={{old=true}}
      c.tbGridHeight.contact={88}
      assertEqual(Avg_5_PhoneCtrl.SetPhone(c, {0,0,'newContact'}), 1, 'enter duration')
      assertEqual(c.lastContact, 'newContact', 'contact assignment')
      assertEqual(#c.tbMsgData.contact, 0, 'clear history')
      assertEqual(#c.tbGridHeight.contact, 0, 'clear cached message heights')

      c=make_controller()
      assertEqual(Avg_5_PhoneCtrl.SetPhone(c, {1,1,'contact'}), 0.6, 'exit duration')
      assertEqual(c.bIsActive, false, 'exit active flag')

      c=make_controller()
      assertEqual(Avg_5_PhoneCtrl.SetPhone(c, {2,1,'contact'}), 0, 'reply input move')
      assertEqual(c.actions[1], 'left', 'reply position')
      assertEqual(c.actions[2].reply, true, 'reply field shown')

      c=make_controller()
      assertEqual(Avg_5_PhoneCtrl.SetPhone(c, {3,1,'contact'}), 0.4, 'center move duration')

      c=make_controller()
      assertEqual(Avg_5_PhoneCtrl.SetPhone(c, {4,1,'contact'}), 0, 'record mode duration')
      assertEqual(c.RecordMsg, true, 'record mode flag')
      assertEqual(c.lastContact, 'contact', 'record mode contact')
      assertEqual(Avg_5_PhoneCtrl.SetPhone(c, {0,1,'contact'}), 1.1, 'recorded phone entry duration')
      assertEqual(c.RecordMsg, false, 'record flag reset on entry')
      assertEqual(c.timer.interval, 0.1, 'recorded phone entry delay')

      c=make_controller()
      local result=Avg_5_PhoneCtrl.SetPhoneMsg(c, {0,'willow','synthetic receive',0,'',false,'male-cn','jp-female','jp-male'})
      assertEqual(result, -1, 'receive message suspension')
      assertEqual(#c.tbMsgData.contact, 1, 'message inserted')
      assertEqual(c.tbMsgData.contact[1].msgData[3], 'synthetic receive', 'resolved message text')
      assertEqual(sounds[#sounds], 'ui_cellphone_message_in', 'incoming sound')
      assertEqual(c.tbLogData.sContent, 'synthetic receive', 'phone history text')
      assertEqual(c.tbLogData.sVoice, '', 'phone history voice')
      c=make_controller()
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsg(c, {0,'willow','dedupe',0,'',false}, false, 12), -1, 'first process message')
      local previousRefresh=c.refreshed
      local duplicate=Avg_5_PhoneCtrl.SetPhoneMsg(c, {0,'willow','ignored',0,'',false}, false, 12)
      assertEqual(duplicate, nil, 'duplicate process result')
      assertEqual(#c.tbMsgData.contact, 1, 'duplicate process does not append')
      assertEqual(c.refreshed, previousRefresh + 1, 'duplicate process refreshes existing history')

      c=make_controller()
      c.RecordMsg=true
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsg(c, {1,'main','synthetic reply',0,'',false}), 0, 'recorded message is nonblocking')

      c=make_controller()
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsg(c, {3,'willow','sample-image',1,'',false}), -1, 'image message suspension')
      assertEqual(c.tbMsgData.contact[1].msgData[6][1], 320, 'image width')
      assertEqual(c.tbMsgData.contact[1].msgData[6][2], 180, 'image height')

      c=make_controller()
      c._CalcTextAnimDuration=function(_, text) return #text/10 end
      assertEqual(Avg_5_PhoneCtrl.SetPhoneThinking(c, {'pose-b','002','none','thinking text','male alternate'}), -1, 'thinking suspension')
      assertEqual(textAnimation.text, 'thinking text', 'female/default thinking text')
      assertEqual(c.timer.interval, 1.3, 'thinking reveal timer')
      c._panel.bIsPlayerMale=true
      Avg_5_PhoneCtrl.SetPhoneThinking(c, {'pose-b','002','none','thinking text','male text'})
      assertEqual(textAnimation.text, 'male text', 'optional male thinking text')

      c=make_controller()
      c._panel.bIsPlayerMale=true
      local choiceResult=Avg_5_PhoneCtrl.SetPhoneMsgChoiceBegin(c,
        {'group-1','female A','female B','','male A','','male C',''}, false, 7)
      assertEqual(choiceResult, -1, 'choice waits for player')
      assertEqual(c.tbMsgData.contact[1].type, 2, 'choice row type')
      assertEqual(c.tbMsgData.contact[1].msgData.groupID, 'group-1', 'choice group')
      assertEqual(c.tbMsgData.contact[1].msgData.msgType, 1, 'text choice type')
      assertEqual(c.tbMsgData.contact[1].msgData.sAvgCharId, 'main', 'default choice speaker')
      assertEqual(c.tbMsgData.contact[1].msgData.choices[1], 'male A', 'male choice variant')
      assertEqual(c.tbMsgData.contact[1].msgData.choices[2], 'female B', 'empty male variant falls back')
      assertEqual(c.tbMsgData.contact[1].msgData.choices[3], 'male C', 'third male choice variant')
      assertEqual(c.tbGridHeight.contact[1], 10+20+30+40+(60+5)+(80+5)+(60+5)+14, 'text choice height')
      local choiceRefresh=c.refreshed
      Avg_5_PhoneCtrl.SetPhoneMsgChoiceBegin(c, {'group-1','ignored'}, false, 7)
      assertEqual(#c.tbMsgData.contact, 1, 'duplicate process does not append choice')
      assertEqual(c.refreshed, choiceRefresh+1, 'duplicate choice refreshes history')

      c=make_controller()
      Avg_5_PhoneCtrl.SetPhoneMsgChoiceBegin(c, {'group-2','pic_sample','',''}, false)
      assertEqual(c.tbMsgData.contact[1].msgData.msgType, 4, 'picture choice type')
      assertEqual(c.tbGridHeight.contact[1], 461, 'image choice fixed height')

      c=make_controller()
      Avg_5_PhoneCtrl.SetPhoneMsgChoiceBegin(c, {'group-3','emoji_flower_a','',''}, false)
      assertEqual(c.tbMsgData.contact[1].msgData.msgType, nil, 'emoji type is absent from source enum')

      c=make_controller()
      Avg_5_PhoneCtrl.SetPhoneMsgChoiceBegin(c, {'group-4','choice','','','','','','avg3_100'}, false)
      assertEqual(c.tbMsgData.contact[1].msgData.sAvgCharId, 'avg3_100', 'explicit choice speaker')

      c=make_controller()
      c.tbChoiceDecision.contact={{groupID='1', choiceIndex='2'}}
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsgChoiceJumpTo(c, {'1','2'}), 0, 'same recorded branch')
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsgChoiceJumpTo(c, {'1','1'}), 0, 'different recorded branch')
      assertEqual(c.endedChoice, 1, 'different recorded branch closes choice')
      c=make_controller()
      c.tbChoiceDecision.contact={{groupID='1', choiceIndex='2'}}
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsgChoiceJumpTo(c, {'2','1'}), -1, 'unrecorded branch remains pending')
      assertEqual(Avg_5_PhoneCtrl.SetPhoneMsgChoiceEnd(c, {'group-1'}), 0, 'choice end returns without waiting')

      return {
        cases={'SetPhone modes 0–4 and continuation durations', 'history clearing and contact selection',
          'incoming text message and message log', 'recorded message continuation',
          'process-key duplicate suppression', 'image message sizing', 'thinking text reveal and optional male field'},
        caveat='Mocked UI, timers, Wwise, locale, assets, and story input'
      }
    """)
    result = {key: value for key, value in results.items() if key != "cases"}
    result["cases"] = [results["cases"][i] for i in range(1, len(results["cases"]) + 1)]
    result["cases"] += [
        "phone choice construction, gender fallback, and text height",
        "choice process-key deduplication",
        "picture choice type and fixed height",
        "emoji choice lookup against absent enum member",
        "explicit choice speaker selection",
        "recorded choice path, end marker, and pending branch",
    ]
    result["source"] = {
        "commit": source_commit,
        "path": "Lua/Game/UI/Avg/Avg_5_PhoneCtrl.lua",
        "sha256": hashlib.sha256(source_bytes).hexdigest(),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
