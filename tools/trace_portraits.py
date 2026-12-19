"""Export the layers required by actor checkpoints from supplied AVG bundles."""
import argparse
import json
from pathlib import Path
import UnityPy
from inventory_live2d import digest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('bundles',type=Path,nargs='+')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    required=set()
    for point in json.loads(args.trace.read_text())['checkpoints'].values():
        for actor,data in point['actors'].items():
            actor=data['resource']
            for suffix in ('001',data['sFace']):
                required.add(f"{actor}_{data['sBody']}_{suffix}")
            required.update(layer['sprite'] for layer in data.get('fade',{}).get('layers',[]))
    sprites,offsets,bundles={},{},{}
    for path in args.bundles:
        env=UnityPy.load(str(path))
        bundles[str(path)]=digest(path)
        for o in env.objects:
            if o.type.name=='MonoBehaviour' and o.peek_name() and o.peek_name().startswith('avg'):
                d=o.read_typetree()
                if 'arrData' in d:
                    for row in d['arrData']:
                        if row['nPanelId']==99:
                            pose=chr(96+row['nPoseIndex'])
                            key=d['m_Name']+'_'+pose
                            if key in offsets:
                                raise ValueError('Ambiguous offset '+key)
                            offsets[key]=[{k:row['f'+k+str(i)] for k in 'XYS'} for i in (1,2)]
            if o.type.name!='Sprite' or o.peek_name() not in required:
                continue
            d=o.read_typetree()
            name=d['m_Name']
            if name in sprites or Path(name).name!=name:
                raise ValueError(name)
            image=o.read().image
            out=args.output/(name+'.png')
            image.save(out)
            sprites[name]=dict(bundle=str(path),id=str(o.path_id),sha256=digest(out),
                pivot=d['m_Pivot'],rect=d['m_Rect'],offset=d['m_RD']['textureRectOffset'],
                ppu=d['m_PixelsToUnits'],size=image.size)
    missing=sorted(required-set(sprites))
    report=dict(schema='avg-trace-portraits-v1',bundles=bundles,sprites=sprites,offsets=offsets,missing=missing)
    (args.output/'manifest.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(len(sprites),'sprites',len(offsets),'offsets',len(missing),'unresolved',missing)


if __name__=='__main__':
    main()
