#!/usr/bin/env python3
"""Probe SetCameraAperture and its transition-event listener from pinned Lua."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from lupa import LuaRuntime


SOURCE_COMMIT = "3992508e999f96ea1bde3585d6a1c232d03a3d15"


def method(source, signature):
    start = source.index(signature)
    end = source.find("\nfunction ", start + 1)
    return source[start:] if end == -1 else source[start:end]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("/tmp/ss-lua-research"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    commit = subprocess.check_output(
        ["git", "-C", str(args.repo), "rev-parse", "HEAD"], text=True
    ).strip()
    if commit != SOURCE_COMMIT:
        raise SystemExit(f"expected source commit {SOURCE_COMMIT}, got {commit}")
    source_path = args.repo / "Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua"
    raw = source_path.read_bytes()
    source = raw.decode("utf-8-sig")

    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('''
      Avg_4_TalkCtrl={}
      Vector3={one={scale='one'},zero={scale='zero'}}
      fades,alphas={},{}
      NovaAPI={
        SetCanvasGroupDoFade=function(node,target,duration,unscaled)
          fades[#fades+1]={node=node,target=target,duration=duration,unscaled=unscaled}
        end,
        SetCanvasGroupAlpha=function(node,target)
          alphas[#alphas+1]={node=node,target=target}
        end
      }
      function make_controller()
        return { _mapNode={trCameraAperture={},cg_CameraAperture={name='aperture'}} }
      end
    ''')
    for name in ("SetCameraAperture", "OnEvent_AVG_SetCameraAperture"):
        lua.execute(method(source, f"function Avg_4_TalkCtrl:{name}("))
    result = lua.execute('''
      local function eq(a,b,label) assert(a==b,label .. ': ' .. tostring(a) .. ' != ' .. tostring(b)) end
      local c=make_controller()
      eq(Avg_4_TalkCtrl.SetCameraAperture(c,{true}),0,'visible command returns immediately')
      eq(c._mapNode.trCameraAperture.localScale,Vector3.one,'true sets aperture scale to one')
      eq(Avg_4_TalkCtrl.SetCameraAperture(c,{false}),0,'hidden command returns immediately')
      eq(c._mapNode.trCameraAperture.localScale,Vector3.zero,'false sets aperture scale to zero')

      Avg_4_TalkCtrl.OnEvent_AVG_SetCameraAperture(c,0,0.4,true)
      eq(fades[1].target,0,'close event fades aperture group out')
      eq(fades[1].duration,0.4,'close event uses received duration')
      eq(fades[1].unscaled,true,'close event requests unscaled tween')
      Avg_4_TalkCtrl.OnEvent_AVG_SetCameraAperture(c,1,0.4,true)
      eq(fades[2].target,1,'open event fades aperture group in')
      Avg_4_TalkCtrl.OnEvent_AVG_SetCameraAperture(c,1,4,false)
      eq(alphas[1].target,1,'nonwaiting event sets alpha immediately')
      Avg_4_TalkCtrl.OnEvent_AVG_SetCameraAperture(c,0,0,true)
      eq(alphas[2].target,0,'nonpositive duration uses immediate alpha even when wait is true')
      return {cases={
        'SetCameraAperture true/false scale and zero scheduler return',
        'close/open transition event targets and timed fade arguments',
        'nonwaiting and nonpositive-duration events use immediate alpha'
      }}
    ''')
    payload = {
        "cases": [result["cases"][i] for i in range(1, len(result["cases"]) + 1)],
        "caveat": "Original Lua methods with mocked Transform, CanvasGroup, Vector3, and NovaAPI services",
        "source": {
            "commit": commit,
            "path": "Lua/Game/UI/Avg/Avg_4_TalkCtrl.lua",
            "sha256": hashlib.sha256(raw).hexdigest(),
        },
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
