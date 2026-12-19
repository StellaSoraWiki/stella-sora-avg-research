#!/usr/bin/env python3
"""Find story image paths in user-selected Unity bundles; optionally export sprites."""
import argparse
from collections import defaultdict
import glob
import hashlib
import json
from pathlib import Path
import UnityPy


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--inventory', type=Path, required=True)
    ap.add_argument('--bundle-glob', action='append', required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--extract-dir', type=Path)
    args = ap.parse_args()
    inventory = json.loads(args.inventory.read_text(encoding='utf8'))
    paths = sorted({r['source_path_before_gender_personality_remap'] for r in inventory['background_rows']
                    if r['source_path_before_gender_personality_remap']})
    requested = {('assets/assetbundles/' + p + '.png').lower():p for p in paths}
    files = sorted({Path(f) for pattern in args.bundle_glob for f in glob.glob(pattern)})
    matches, errors = defaultdict(list), []
    for path in files:
        try:
            env = UnityPy.load(str(path))
            found = [(name,obj) for name,obj in env.container.items() if name.lower() in requested]
            if not found:
                continue
            bundle_hash = digest(path)
            for name,obj in found:
                source = requested[name.lower()]
                entry = {'bundle':str(path),'bundle_sha256':bundle_hash,'container':name,
                         'path_id':obj.path_id,'type':obj.type.name}
                if args.extract_dir and obj.type.name == 'Sprite':
                    out = args.extract_dir / bundle_hash[:12] / (Path(source).name + '.png')
                    try:
                        image = obj.read().image
                        out.parent.mkdir(parents=True,exist_ok=True)
                        image.save(out)
                        entry.update({'extracted':str(out),'size':list(image.size),'image_sha256':digest(out)})
                    except Exception as e:
                        entry['extract_error'] = str(e)
                matches[source].append(entry)
        except Exception as e:
            errors.append({'bundle':str(path),'error':str(e)})
    result = {'schema':'story-image-discovery-v1','inventory_sha256':digest(args.inventory),
              'bundle_globs':args.bundle_glob,'bundle_count':len(files), 'errors':errors,
              'assets':{p:matches[p] for p in paths}, 'missing':[p for p in paths if not matches[p]],
              'limits':'Only explicitly globbed bundles scanned; path matching is case-insensitive. Not proof of runtime bundle selection or rendered appearance.'}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(f'bundles={len(files)} paths={len(paths)} matched={len(paths)-len(result["missing"])} errors={len(errors)}')
    print('missing:', ', '.join(result['missing']))


if __name__ == '__main__':
    main()
