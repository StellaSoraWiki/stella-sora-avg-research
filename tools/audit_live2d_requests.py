"""Join trusted Lua SetCharL2D requests against the unsuffixed prefab's clip array."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import UnityPy
from lupa import LuaRuntime
from inventory_live2d import digest
from export_avg_live2d import one


def dependencies(path, actor):
    env = UnityPy.load(str(path))
    root = env.container[f'assets/assetbundles/actor2d/characteravg/{actor}/{actor}.prefab']
    transform = root.read().m_Component[0].component.read()
    for name in ('root','----live2d_modle----'):
        transform = one(c.read() for c in transform.m_Children if c.read().m_GameObject.read().m_Name==name)
    candidates = []
    for child in transform.m_Children:
        obj = child.read().m_GameObject.read()
        for part in obj.m_Component:
            ptr = part.component
            if ptr.type.name != 'MonoBehaviour':
                continue
            data = ptr.read_typetree()
            if 'clips' in data and 'endClips' in data:
                candidates.append((obj.m_Name,ptr.path_id,data['clips']))
    model, player, clips = one(candidates)
    refs = defaultdict(list)
    for c in clips:
        i = c['m_FileID']
        cab = Path(root.assetsfile.externals[i-1].path).name if i else root.assetsfile.name
        refs[(cab, i == 0)].append(c['m_PathID'])
    return dict(model=model,player=str(player)), refs


def inspect(job):
    actor, path, index = job
    result = dict(actor=actor, path=str(path))
    try:
        result['sha256'] = digest(path)
        info, refs = dependencies(path,actor)
        result.update(info)
        result['sources'] = []
        names = []
        for (cab, local), ids in refs.items():
            candidates = [path] if local else list(map(Path,index[cab]))
            owner = one(candidates) if len(candidates)==1 else one(p for p in candidates if p.parent==path.parent)
            env = UnityPy.load(str(owner))
            objects = {o.path_id:o for o in env.objects if o.assets_file.name==cab}
            for i in ids:
                obj = objects[i]
                if obj.type.name != 'AnimationClip':
                    raise ValueError('Unexpected clip type '+obj.type.name)
                names.append(obj.peek_name() or obj.read().m_Name)
            result['sources'].append(dict(cab=cab,local=local,candidates=list(map(str,candidates)),path=str(owner),sha256=digest(owner),clipIDs=list(map(str,ids))))
        result['names'] = names
    except Exception as error:
        result['error'] = type(error).__name__+' '+str(error)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('config',type=Path,help='Trusted source directory. Executes Lua.')
    parser.add_argument('index',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--jobs',type=int,default=3)
    args = parser.parse_args()
    index = json.loads(args.index.read_text())['owners']
    paths = defaultdict(set)
    for items in index.values():
        for name in items:
            path = Path(name)
            if path.stem.startswith('char_avg_2d_'):
                paths[path.stem.removeprefix('char_avg_2d_')].add(path)
    lua = LuaRuntime()
    evaluate = lua.eval('function(s) return assert(load(s,"story","t",{}))() end')
    rows, sources = [], {}
    for path in sorted(args.config.glob('*.lua')):
        if b'SetCharL2D' not in path.read_bytes():
            continue
        data = evaluate(path.read_text(encoding='utf-8-sig'))
        sources[path.name] = digest(path)
        group = None
        for i in range(1,len(data)+1):
            row = data[i]
            if row.cmd == 'SetGroupId':
                group = row.param[1]
            if row.cmd != 'SetCharL2D':
                continue
            actor, op, emoji, anim, flag = [row.param[j] for j in range(1,6)]
            request = 'idle' if op % 2 else (anim if op==0 and anim else None)
            rows.append(dict(story=path.name,group=group,row=i,actor=actor,op=op,emoji=emoji,
                             animation=anim,flag=flag,request=request))
    actors = sorted({r['actor'] for r in rows})
    jobs = [(a,p,index) for a in actors for p in sorted(paths[a])]
    variants = defaultdict(list)
    with ProcessPoolExecutor(max_workers=args.jobs, max_tasks_per_child=5) as pool:
        for result in pool.map(inspect,jobs):
            variants[result['actor']].append(result)
            print(result['actor'], result.get('error',result.get('model')), flush=True)
    for row in rows:
        choices = variants[row['actor']]
        request = row['request']
        if not request:
            status = 'no-motion'
        elif not choices:
            status = 'missing-bundle'
        elif any('error' in choice for choice in choices):
            status = 'unresolved'
        else:
            matches = [request in choice['names'] for choice in choices]
            status = 'all' if all(matches) else ('some' if any(matches) else 'none')
        row['match'] = status
    counts = Counter(r['match'] for r in rows)
    out = dict(schema='avg-motion-audit-v1',config=str(args.config),sources=sources,
               counts=counts,variants=variants,rows=rows)
    args.output.write_text(json.dumps(out,indent=2)+'\n')
    print(counts)


if __name__=='__main__':
    main()
