#!/usr/bin/env python3
"""Execute trusted source definitions and story data to reconcile command sets.

Requires lupa; only use on trusted local checkout. This is a coverage index, not
a complete behavioral specification or a secure sandbox for arbitrary Lua.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import subprocess

from lupa import LuaRuntime, lua_type


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', type=Path, default=Path('/tmp/ss-lua-research'))
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args()
    root = args.repo / 'Lua/Game/UI/Avg'
    paths = {name: root / name for name in ('AvgCmdDefine.lua', 'AvgCmdEnum.lua',
             'AvgCmdParamOptionDefine.lua', 'AvgPanel.lua', 'Editor/CmdInfo.lua')}
    lua = LuaRuntime(unpack_returned_tuples=True)
    lua.execute('function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end')
    enum = lua.execute(paths['AvgCmdEnum.lua'].read_text(encoding='utf8'))
    options = lua.execute(paths['AvgCmdParamOptionDefine.lua'].read_text(encoding='utf8'))
    lua.globals().ENUM = enum
    lua.globals().OPTIONS = options
    lua.execute('function require(n) if n=="Game.UI.Avg.AvgCmdEnum" then return ENUM elseif n=="Game.UI.Avg.AvgCmdParamOptionDefine" then return OPTIONS else error(n) end end')
    definitions, _ = lua.execute(paths['AvgCmdDefine.lua'].read_text(encoding='utf8'))
    option_name = lua.eval('function(v) for k,x in pairs(OPTIONS) do if x==v then return k end end return nil end')
    def value(v):
        if lua_type(v) == 'table':
            return {'lua_table_entries': [{'key': value(k), 'value': value(v[k])}
                                          for k in sorted(v.keys(), key=lambda x: (type(x).__name__, str(x)))]}
        return v
    panel = paths['AvgPanel.lua'].read_text(encoding='utf8')
    start = panel.index('function AvgPanel:BindCmdProcFunc()')
    end = panel.index('\nfunction AvgPanel:DelayRunInAvgEditor()', start)
    lua.execute('AvgPanel={}\n' + panel[start:end])
    lua.execute('''selfStub=setmetatable({FindCmdProcFunc=function(self,c,f) return {controller=c,handler=f} end},
       {__index=function(self,k) return k end}); AvgPanel.BindCmdProcFunc(selfStub)''')
    dispatch = lua.globals().selfStub.mapProcFunc
    editor = paths['Editor/CmdInfo.lua'].read_text(encoding='utf8')
    methods = defaultdict(dict)
    for line, text in enumerate(editor.splitlines(), 1):
        m = re.match(r'function CmdInfo\.(VisualizedCmd|TbDataToCfgStr|ParseParam)_(\w+)\(', text)
        if m:
            methods[m.group(2)][m.group(1)] = line
    source_definition = paths['AvgCmdDefine.lua'].read_text(encoding='utf8')
    definition_lines = {m.group(1): source_definition[:m.start()].count('\n') + 1
                        for m in re.finditer(r'^  ([A-Za-z]\w*) = \{', source_definition, re.M)}

    # Only table-returning configs in this pinned, trusted repository are evaluated.
    load = lua.eval('function(s) local f,e=load(s,"config","t",{}); if not f then error(e) end; return f() end')
    extract = lua.eval('function(t) local out={} for i,r in ipairs(t) do if type(r)~="table" or type(r.cmd)~="string" then error("invalid row "..i) end out[i]=r.cmd end return out end')
    corpus, slice_counts = Counter(), Counter()
    story_counts = {}
    failures = []
    files = sorted(root.glob('_*/Config/*.lua'))
    for path in files:
        rel = str(path.relative_to(root))
        try:
            rows = extract(load(path.read_text(encoding='utf8')))
            values = [rows[i] for i in range(1, len(rows)+1)]
            corpus.update(values)
            if rel in ('_en/Config/CG_disc4055.lua', '_en/Config/DP_multi01.lua'):
                story_counts[rel] = {'rows': len(values), 'commands': dict(sorted(Counter(values).items()))}
            if rel == '_en/Config/CG_disc4055.lua':
                slice_counts.update(values[356:])
        except Exception as exc:
            failures.append({'file': rel, 'error': str(exc).split('\n')[0]})
    names = sorted(set(definitions.keys()) | set(dispatch.keys()) | set(methods) | set(corpus))
    command_rows = []
    for name in names:
        d = definitions[name]
        binding = dispatch[name]
        row = {'name': name, 'definition_line': definition_lines.get(name),
               'runtime_binding': None if binding is None else {'controller': binding['controller'] or 'AvgPanel',
                                                               'handler': binding['handler'] or binding['func']},
               'editor_method_lines': methods.get(name, {}), 'corpus_occurrences': corpus[name],
               'fleeting_slice_occurrences': slice_counts[name]}
        if d is not None:
            params = d['param']
            row['definition'] = {'category': d['category'], 'name': d['name'], 'preview': d['preview'],
                                 'allow': [d['allow'][i] for i in range(1, len(d['allow'])+1)] if d['allow'] else None,
                                 'params': []}
            if params:
                for i in range(1, len(params)+1):
                    p = params[i]
                    opt = p[4]
                    row['definition']['params'].append({'index': i, 'type': value(p[1]), 'default': value(p[2]),
                        'widget_type': value(p[3]), 'options': (option_name(opt) or value(opt)) if lua_type(opt) == 'table' else opt,
                        'label': value(p[5])})
        command_rows.append(row)
    result = {'method': 'trusted Lua evaluation of definitions, explicit runtime bindings and config rows; editor methods located by text scan',
              'lua_version': lua.eval('_VERSION'), 'repo_commit': subprocess.check_output(['git','-C',str(args.repo),'rev-parse','HEAD'],text=True).strip(),
              'source_sha256': {n: hashlib.sha256(p.read_bytes()).hexdigest() for n,p in paths.items()},
              'config_glob': '_*/Config/*.lua', 'config_files': len(files), 'config_failures': failures,
              'fixture_counts': story_counts, 'fleeting_slice_start_1_based': 357,
              'commands': command_rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(f'files={len(files)} failures={len(failures)} definitions={len(list(definitions.keys()))} dispatch={len(list(dispatch.keys()))} command_names={len(names)}')
    print('story commands without runtime binding:', ', '.join(r['name'] for r in command_rows if r['corpus_occurrences'] and not r['runtime_binding']))


if __name__ == '__main__':
    main()
