"""Decode installed AgentSpecialPerformance records and check trusted Lua group selection."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from lupa import LuaRuntime


def decode(schema, table):
    descriptors = descriptor_pb2.FileDescriptorSet.FromString(schema)
    pool = descriptor_pool.DescriptorPool()
    for f in descriptors.file:
        pool.Add(f)
    cls = message_factory.GetMessageClass(pool.FindMessageTypeByName('nova.client.AgentSpecialPerformance'))
    n, = struct.unpack_from('<H',table,4)
    version = table[6:6+n].decode()
    pos = 6+n+2
    count, = struct.unpack_from('<I',table,pos)
    pos += 4
    rows = []
    seen = set()
    for _ in range(count):
        key, size = struct.unpack_from('<IH',table,pos)
        item = cls.FromString(table[pos+6:pos+6+size])
        if item.Id!=key or key in seen:
            raise ValueError(f'Inconsistent record at {pos}')
        seen.add(key)
        rows.append(dict(id=key,offset=pos,characters=list(item.CharId),weight=item.Weight,
                         story=item.Avg,group=item.AVGGroupId))
        pos += 6+size
    if pos!=len(table):
        raise ValueError('Unexpected table length')
    return version,rows


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('repo',type=Path)
    parser.add_argument('table',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--team',type=int,nargs='+',required=True)
    parser.add_argument('--locale',default='_en')
    a=parser.parse_args()
    game=a.repo/'Lua/Game'
    avg=game/'UI/Avg'
    schema=game/'CodeGen/table.pb'
    dispatch=a.repo/'Lua/GameCore/Data/DataClass/DispatchData.lua'
    panel=avg/'AvgPanel.lua'
    version,rows=decode(schema.read_bytes(),a.table.read_bytes())
    sources={}
    def read(path):
        raw=path.read_bytes()
        sources[str(path)]=sha256(raw).hexdigest()
        return raw.decode('utf-8-sig')
    lua=LuaRuntime()
    source=read(panel)
    lua.execute('AvgPanel={}\n'+source[source.index('function AvgPanel:ParseGroup('):source.index('function AvgPanel:FindCmdProcFunc(')])
    evaluate=lua.eval('function(s) return assert(load(s,"story","t",{}))() end')
    stories={}
    for row in rows:
        name=row['story']
        if Path(name).name!=name:
            raise ValueError('Invalid config name')
        path=avg/a.locale/'Config'/(name+'.lua')
        if not path.exists():
            row['status']='missing-story'
            continue
        if name not in stories:
            story=evaluate(read(path))
            for i in range(1,len(story)+1):
                story[i].ordinal=i
            stories[name]=story
        selected=lua.globals().AvgPanel.ParseGroup(lua.globals().AvgPanel,stories[name],name[:2],row['group'])
        commands=[selected[i] for i in range(1,len(selected)+1)]
        row['rows']=[r.ordinal for r in commands]
        row['actors']=sorted({r.param[1] for r in commands if r.cmd=='SetCharL2D'})
        row['talks']=sum(r.cmd=='SetTalk' for r in commands)
        row['status']='matched' if row['talks'] else 'no-dialogue'
        if row['talks'] and row['actors']!=sorted('avg1_'+str(i) for i in row['characters']):
            row['status']='actor-difference'
    s=read(dispatch)
    start=s.index('local function RandomSpecialPerformance(')
    method=s[start:s.index('\nend',start)+4]
    lua.execute("""
        ConfigTable={Get=function() return records end}
        function ForEachTableLine(t,cb) for _,r in ipairs(t) do cb(r) end end
        function table.indexof(t,x) for i,v in ipairs(t) do if v==x then return i end end return 0 end
        math.random=function(lo,hi) assert(lo==1 and hi==expected and roll<=hi) return roll end
    """+method+'\nselectPerformance=RandomSpecialPerformance')
    lua.globals().records=lua.table_from([dict(Id=r['id'],CharId=r['characters'],Weight=r['weight']) for r in rows],recursive=True)
    team=lua.table_from(a.team)
    eligible={r['id']:r['weight'] for r in rows if set(r['characters']).issubset(a.team)}
    total=sum(eligible.values())
    if total<=0:
        raise ValueError('No positive team weight')
    lua.globals().expected=total
    tally=Counter()
    for ticket in range(1,total+1):
        lua.globals().roll=ticket
        tally[lua.globals().selectPerformance(team)]+=1
    if tally!=eligible:
        raise ValueError('Selector disagrees with weight table')
    for p in (schema,a.table):
        sources[str(p)]=sha256(p.read_bytes()).hexdigest()
    result=dict(schema='dispatch-groups-v1',headerVersion=version,sources=sources,locale=a.locale,
                team=a.team,weightTotal=total,selectedCounts=tally,statuses=Counter(r['status'] for r in rows),records=rows)
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(result['statuses'],total,tally)


if __name__=='__main__':
    main()
