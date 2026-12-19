"""Index installed UI animation durations for the AVG trace."""
import argparse
import json
from pathlib import Path
import UnityPy
from inventory_live2d import digest


def scan(path):
    clips = {}
    for obj in UnityPy.load(str(path)).objects:
        if obj.type.name != 'AnimationClip':
            continue
        name = obj.peek_name()
        if not name.startswith(('char_head_framert_FramePos', 'Stage')):
            continue
        data = obj.read_typetree()
        clip = data['m_MuscleClip']
        if name in clips:
            raise ValueError(f'Ambiguous animation {name}')
        clips[name] = dict(id=str(obj.path_id), fps=data['m_SampleRate'],
                           seconds=clip['m_StopTime'] - clip['m_StartTime'])
    return dict(bundle=str(path),sha256=digest(path),clips=clips)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('output',type=Path)
    a = p.parse_args()
    versions = [scan(path) for path in sorted(a.root.rglob('ui_avg.unity3d'))]
    if not versions:
        raise ValueError('No AVG bundle')
    a.output.write_text(json.dumps(versions,indent=2,sort_keys=True)+'\n')
    print([len(v['clips']) for v in versions])
