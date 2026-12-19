#!/usr/bin/env python3
"""Export Actor2D offset asset data from a Unity bundle without altering it."""
import argparse
import hashlib
import json
from pathlib import Path
import UnityPy


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('bundle', type=Path)
    ap.add_argument('asset_name')
    ap.add_argument('output', type=Path)
    args = ap.parse_args()
    candidates = []
    for obj in UnityPy.load(str(args.bundle)).objects:
        if obj.type.name != 'MonoBehaviour':
            continue
        try:
            data = obj.read_typetree()
        except Exception:
            continue
        if data.get('m_Name') == args.asset_name and isinstance(data.get('arrData'), list):
            candidates.append((obj.path_id, data))
    if len(candidates) != 1:
        raise ValueError(f'expected one matching offset asset; found {len(candidates)}')
    path_id, data = candidates[0]
    out = {'schema': 'actor2d-offset-extract-v1', 'bundle': str(args.bundle),
           'bundle_sha256': sha256(args.bundle), 'asset_name': args.asset_name,
           'path_id': path_id, 'typetree': data,
           'interpretation': 'Serialized fields only; GetOffsetData behavior is not established by this export.'}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(out, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    print(f'{args.asset_name}: {len(data["arrData"])} offset entries; path ID {path_id}')


if __name__ == '__main__':
    main()
