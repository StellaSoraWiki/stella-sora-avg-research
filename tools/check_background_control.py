#!/usr/bin/env python3
"""Probe pinned CtrlBg Lua with stubbed Unity calls; no rendering is performed."""
import argparse
import hashlib
import json
from pathlib import Path
from lupa import LuaRuntime


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    path = args.repo / 'Lua/Game/UI/Avg/Avg_1_BgCtrl.lua'
    source = path.read_text(encoding='utf8')
    start = source.index('function Avg_1_BgCtrl:CtrlBg(')
    end = source.index('\nfunction Avg_1_BgCtrl:SetFx(', start)
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
Avg_1_BgCtrl={}
Vector2=function(x,y) return {x=x,y=y} end
Vector3=function(x,y,z) return {x=x,y=y,z=z} end
Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
Quaternion={Euler=function(x,y,z) return {x=x,y=y,z=z} end}
Ease={Linear='linear'}; RotateMode={FastBeyond360='fast'}
dotween_callback_handler=function(self, f) return f end
local function tween(kind,target,duration)
  local t={kind=kind,target=target,duration=duration}
  function t:SetUpdate(v) self.update=v end
  function t:SetEase(v) self.ease=v end
  table.insert(log, t); return t
end
NovaAPI={
  GetImageColor=function(img) return img.color end,
  SetImageColor=function(img,c) img.color=c end,
  ImageDoColor=function(img,c,d,u) local t=tween('color',c,d); t.update=u; return t end,
  DoShakeEffect=function() end, StopShakeEffect=function() end,
}
function make_ctrl()
  log={}
  local function surface()
    local rt={pivot=Vector2(.5,.5), anchoredPosition=Vector2(10,20), rect={width=1000,height=500}, localScale=Vector3(1,1,1)}
    function rt:DOAnchorPos(v,d) return tween('position',v,d) end
    function rt:DOScale(v,d) return tween('scale',v,d) end
    local transform={}
    function transform:DOLocalRotate(v,d,mode) local t=tween('rotation',v,d); t.mode=mode; return t end
    local img={color=Color(.8,.8,.8,.7),transform=transform}
    local eft={enabled=false,blurMode=false}
    function eft:DOEffectAndTransitionGray(v,d) return tween('gray',v,d) end
    function eft:DOEffectAndTransitionBlur(v,d) return tween('blur',v,d) end
    return rt,img,eft,{}
  end
  local rt,img,eft,go=surface(); local frt,fimg,feft,fgo=surface()
  local c={rtBg=rt,imgBg=img,eftBg=eft,goCurBgIns=go,rtFg=frt,imgFg=fimg,eftFg=feft,goCurFgIns=fgo,mapPresetShake={}}
  function c:CheckOffScreenInited() end
  function c:LoadPresetShake() end
  function c:_OptimizeUIEft() end
  return c
end
''' + source[start:end])
    fn = lua.globals().Avg_1_BgCtrl.CtrlBg
    make = lua.globals().make_ctrl
    results = []

    def run(name, params, check):
        ctrl = make()
        p = lua.table_from(params)
        returned = fn(ctrl, p)
        check(ctrl, returned, lua.globals().log)
        results.append({'case': name, 'passed': True})

    def immediate(c, ret, log):
        assert ret == 0 and len(log) == 0
        assert (c.rtBg.pivot.x, c.rtBg.pivot.y) == (0.7, 0.5)
        assert abs(c.rtBg.anchoredPosition.x - 210) < 1e-9
        assert c.rtBg.anchoredPosition.y == 42
        assert c.rtBg.localScale.x == 1.5

    def timed(c, ret, log):
        assert ret == 1.5 and len(log) == 2
        assert log[1].kind == 'position' and log[1].target.x == 100 and log[1].target.y == 20
        assert log[2].kind == 'rotation' and log[2].target.z == -40 and log[2].mode == 'fast'
        assert log[1].update and log[1].ease == 'linear'
        assert c.rtBg.anchoredPosition.x == 10  # the stub does not run the tween

    def foreground(c, ret, log):
        assert ret == 0 and len(log) == 1 and log[1].kind == 'blur'
        assert c.eftFg.enabled and c.eftFg.blurMode and not c.eftBg.enabled
        assert log[1].duration == 5

    def tint(c, ret, log):
        assert ret == 0 and len(log) == 0
        assert (c.imgBg.color.r, c.imgBg.color.g, c.imgBg.color.b, c.imgBg.color.a) == (.4, .4, .4, .7)

    def wait_without_changes(c, ret, log):
        assert ret == 2 and len(log) == 0

    run('instant pivot preserves visual position before optional axis override',
        {1:.7, 4:42, 5:1.5, 10:'none', 11:'Linear', 12:0, 13:True, 14:0}, immediate)
    run('position and rotation tween with blocking duration',
        {3:100, 10:'none', 11:'Linear', 12:1.5, 13:True, 14:0, 15:-40}, timed)
    run('foreground blur starts without blocking',
        {9:1, 10:'none', 11:'Linear', 12:5, 13:False, 14:1}, foreground)
    run('brightness preserves alpha',
        {8:.4, 10:'none', 11:'Linear', 12:0, 13:True, 14:0}, tint)
    run('wait duration is returned even without any changed property',
        {10:'none', 11:'Linear', 12:2, 13:True, 14:0}, wait_without_changes)
    story = args.repo / 'Lua/Game/UI/Avg/_en/Config/CG_disc4055.lua'
    rows = lua.execute(story.read_text(encoding='utf8'))
    ctrl = make()
    for index in (522, 523):
        row = rows[index]
        assert row.cmd == 'CtrlBg' and row.param[1] == 0
        forwarded = lua.table()
        for key, value in row.param.items():
            forwarded[key-1] = value
        assert fn(ctrl, forwarded) == 0
    assert ctrl.rtBg.anchoredPosition.x == 300 and ctrl.rtBg.anchoredPosition.y == 300
    assert ctrl.rtBg.localScale.x == 2 and ctrl.imgBg.transform.localRotation.z == -40
    log = lua.globals().log
    assert len(log) == 1 and log[1].kind == 'position' and log[1].duration == 1.5
    assert log[1].target.x == 100 and log[1].target.y == 300
    results.append({'case':'Fleeting Glimmers rows 522–523 source parameters and stage forwarding', 'passed':True})
    report = {'schema':'background-control-check-v1', 'source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
              'story_sha256':hashlib.sha256(story.read_bytes()).hexdigest(),
              'lua_version':lua.eval('_VERSION'), 'cases':results,
              'limits':'Pinned CtrlBg executes with mocked Unity/tween calls; no tween interpolation, engine state, layout, actual wait scheduling, game build or pixels checked.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
    print(f'{len(results)} CtrlBg source probes passed')


if __name__ == '__main__':
    main()
