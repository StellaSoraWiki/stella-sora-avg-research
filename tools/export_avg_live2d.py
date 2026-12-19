"""Resolve SetCharL2D's unsuffixed prefab to original Cubism assets, offline."""
import argparse
import json
from pathlib import Path
import UnityPy
from inventory_live2d import digest


def one(items):
    item, = items
    return item


def ref(component, field):
    return one(r for r in component['references'] if r['field'] == field)


def lineage(objects, component):
    game = objects[ref(component, 'm_GameObject')['path_id']].read()
    transform = game.m_Component[0].component.read()
    nodes = []
    while True:
        obj = transform.m_GameObject
        nodes.append(dict(name=obj.read().m_Name, id=str(obj.path_id)))
        if not transform.m_Father.path_id:
            return nodes[::-1]
        transform = transform.m_Father.read()


def export(bundle, owners, out, companions=None):
    path = Path(bundle['path'])
    if digest(path) != bundle['sha256']:
        raise ValueError(f'Stale inventory for {path}')
    env = UnityPy.load(str(path))
    asset = one(bundle['serialized_files'])
    objects = {o.path_id:o for o in env.objects if o.assets_file.name == asset['cab']}
    prefab, root = one((k,v) for k,v in env.container.items()
                       if '/characteravg/' in k and k.endswith('.prefab') and Path(k).stem == Path(k).parent.name)
    actor = Path(prefab).stem
    models = [(c,lineage(objects,c)) for c in asset['components'] if c['script']=='CubismModel']
    model, nodes = one((c,n) for c,n in models if n[0]['id']==str(root.path_id))
    player = one(c for c in asset['components'] if c['script']=='L2DAnimPlayer'
                 and ref(c,'m_GameObject') == ref(model,'m_GameObject'))
    moc = ref(model,'_moc')
    def identity(r):
        return (Path(r['external']).name, False) if r['file_id'] else (asset['cab'], True)
    cab, local = identity(moc)
    candidates = [path] if local else list(map(Path,owners[cab]))
    owner = one(candidates) if len(candidates)==1 else one(p for p in candidates if p.parent==path.parent)
    source = env if local else UnityPy.load(str(owner))
    files = {k:v for k,v in source.container.items() if v.assetsfile.name == cab and v.file_id == 0}
    evidence = {}
    # Some patched prefabs embed unnamed dependencies without the authoring JSON.
    # A companion must agree on binary data before we reuse its descriptors.
    if local and not any(v.path_id == moc['path_id'] for v in files.values()):
        if not companions:
            raise ValueError(f'{actor} needs a companion directory containing Cubism descriptors')
        skin = nodes[-1]['name'].split('_')[0]
        if not skin.isdigit():
            raise ValueError('Unknown model naming scheme')
        other = companions / f'char_l2d_{skin}.unity3d'
        package = UnityPy.load(str(other))
        files = {k:v for k,v in package.container.items() if v.file_id == 0}
        evidence = dict(companion=str(other), companionSHA256=digest(other),
                        match='Equal MOC3 bytes, serialized clip payloads and decoded texture pixels')
    def resolve(r):
        if identity(r) != (cab, local):
            raise ValueError('Separate dependency for '+r['field'])
        if evidence:
            obj = objects[r['path_id']]
            if r['field'] == '_moc':
                binary = bytes(obj.read_typetree()['_bytes'])
                return one(k for k,v in files.items() if k.endswith('/'+nodes[-1]['name'].lower()+'.asset')
                           and bytes(v.read_typetree()['_bytes']) == binary)
            return one(k for k,v in files.items() if k.endswith('/'+obj.peek_name().lower()+'.anim')
                       and v.deref().get_raw_data() == obj.get_raw_data())
        return one(k for k,v in files.items() if v.path_id == r['path_id'])
    key = resolve(moc)
    data = files[key].read_typetree()
    binary = bytes(data['_bytes'])
    if not binary.startswith(b'MOC3'):
        raise ValueError('Invalid Cubism model')
    folder = out / actor
    folder.mkdir(parents=True, exist_ok=True)
    resources = {}
    def emit(name, content, original):
        target = folder / name
        if not target.resolve().is_relative_to(folder.resolve()):
            raise ValueError('Invalid asset path')
        target.parent.mkdir(parents=True, exist_ok=True)
        if content is None:
            image = files[original].read().image
            if evidence:
                matches = [str(o.path_id) for o in objects.values() if o.type.name=='Texture2D'
                           and o.peek_name()==Path(original).stem and o.read().image.tobytes()==image.tobytes()]
                evidence.setdefault('matchingTextureIDs',{})[name] = one(matches)
            image.save(target)
        else:
            target.write_bytes(content)
        resources[name] = dict(source=original, id=str(files[original].path_id), sha256=digest(target))
    def read_text(k):
        return files[k].read().m_Script.lstrip('\ufeff').encode('utf8')
    base = key.rsplit('/',1)[0]
    descriptor = key.removesuffix('.asset')+'.model3.json'
    config = json.loads(read_text(descriptor))
    refs = config['FileReferences']
    emit(refs['Moc'], binary, key)
    for name in refs['Textures']:
        emit(name,None,base+'/'+name.lower())
    for field in ('Physics','DisplayInfo','Pose'):
        if field in refs:
            name = refs[field]
            original = base+'/'+name.lower()
            emit(name,read_text(original),original)
    clips = []
    motions = {}
    for r in player['references']:
        if not r['field'].startswith(('clips[','endClips[')):
            continue
        k = resolve(r)
        clip = files[k].read_typetree()
        name = clip['m_Name']
        timing = clip['m_MuscleClip']
        record = dict(slot=r['field'], name=name, id=str(r['path_id']), source=k,
                      unitySeconds=timing['m_StopTime']-timing['m_StartTime'], fps=clip['m_SampleRate'])
        original = k.removesuffix('.anim')+'.motion3.json'
        if original in files:
            raw = read_text(original)
            motion = json.loads(raw)
            meta = motion['Meta']
            record.update(motionSeconds=meta['Duration'], curves=len(motion['Curves']), loop=meta['Loop'])
            if len(motion['Curves']) != meta['CurveCount']:
                raise ValueError('Curve count mismatch')
            filename = 'motions/'+Path(original).name
            if filename in resources and resources[filename]['source']!=original:
                raise ValueError('Duplicate motion filename')
            emit(filename,raw,original)
            record['file'] = filename
            if r['field'].startswith('clips['):
                if name in motions:
                    raise ValueError('Ambiguous motion name')
                motions[name] = [{'File':filename}]
        clips.append(record)
    refs['Motions'] = motions
    emit('model.model3.json',(json.dumps(config,indent=2)+'\n').encode(),descriptor)
    print(actor,nodes[-1]['name'],list(motions),len(clips),flush=True)
    return dict(actor=actor, prefab=prefab, prefabBundle=str(path), prefabSHA256=bundle['sha256'],
                lineage=nodes, player=str(player['path_id']), model=str(model['path_id']),
                cab=cab, owner=str(owner), ownerSHA256=digest(owner), clips=clips, resources=resources, **evidence)


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('inventory',type=Path)
    ap.add_argument('index',type=Path)
    ap.add_argument('output',type=Path)
    ap.add_argument('--companions',type=Path,help='Search this directory for embedded model counterparts')
    args = ap.parse_args()
    index = json.loads(args.index.read_text())
    actors = [export(b,index['owners'],args.output,args.companions) for b in json.loads(args.inventory.read_text())['bundles']]
    report = dict(schema='avg-cubism-export-v1', scanned=index['scanned'], errors=len(index['errors']), actors=actors)
    (args.output/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
