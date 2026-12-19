#!/usr/bin/env python3
"""Inventory Live2D components and their external pointers in Unity bundles."""
import argparse
import hashlib
import json
from pathlib import Path

import UnityPy


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def pointers(value, path=''):
    if isinstance(value, dict):
        if 'm_FileID' in value and 'm_PathID' in value and value['m_PathID']:
            yield {'field': path, 'file_id': value['m_FileID'], 'path_id': value['m_PathID']}
        else:
            for key, child in value.items():
                yield from pointers(child, f'{path}.{key}' if path else key)
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from pointers(child, f'{path}[{i}]')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('bundles', type=Path, nargs='+')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = {'schema': 'live2d-pointer-inventory-v1', 'bundles': [],
              'limitations': 'Component occurrence does not establish prefab ancestry; external pointers require CAB and path ID resolution. Animation behavior and rendering are not established.'}
    for path in args.bundles:
        env = UnityPy.load(str(path))
        files = {}
        for obj in env.objects:
            af = obj.assets_file
            name = af.name
            if name not in files:
                files[name] = {'cab': name, 'externals': [x.path for x in af.externals], 'scripts': {}, 'components': []}
            if obj.type.name == 'MonoScript':
                try:
                    files[name]['scripts'][obj.path_id] = obj.read().m_ClassName
                except Exception:
                    pass
        for obj in env.objects:
            if obj.type.name != 'MonoBehaviour':
                continue
            file = files[obj.assets_file.name]
            try:
                data = obj.read_typetree()
            except Exception:
                continue
            script = data.get('m_Script', {})
            script_name = file['scripts'].get(script.get('m_PathID')) if script.get('m_FileID') == 0 else None
            if script_name not in ('CubismModel', 'L2DAnimPlayer', 'Actor2DOffsetData'):
                continue
            refs = list(pointers(data))
            for ref in refs:
                i = ref['file_id']
                ref['external'] = file['externals'][i-1] if 0 < i <= len(file['externals']) else None
            entry = {'path_id': obj.path_id, 'script': script_name, 'name': data.get('m_Name'), 'references': refs}
            if script_name == 'L2DAnimPlayer':
                entry['animation_events'] = data.get('animEvents')
            file['components'].append(entry)
        for entry in files.values():
            del entry['scripts']
        result['bundles'].append({'path': str(path), 'sha256': digest(path), 'serialized_files': list(files.values())})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    print(f"Inventoried {len(result['bundles'])} bundles")


if __name__ == '__main__':
    main()
