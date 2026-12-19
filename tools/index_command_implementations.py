#!/usr/bin/env python3
"""Join source command bindings to syntax-located Lua methods and prefab evidence.

This is a navigational index, not a semantic or coverage proof. Requires the
versioned tree-sitter dependencies listed in requirements-story-document.txt.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
from tree_sitter import Language,Parser
import tree_sitter_lua


def sha(data):return hashlib.sha256(data).hexdigest()

def parse_functions(path,parser):
    data=path.read_bytes(); tree=parser.parse(data)
    if tree.root_node.has_error: raise ValueError(f'parse error: {path}')
    methods={}
    for node in tree.root_node.named_children:
        if node.type!='function_declaration':continue
        name=next((x for x in node.named_children if x.type in ('method_index_expression','dot_index_expression','identifier')),None)
        if name is None:continue
        key=data[name.start_byte:name.end_byte].decode('utf8')
        if key in methods:raise ValueError(f'duplicate method {key} in {path}')
        methods[key]=(node,data[node.start_byte:node.end_byte])
    return methods


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo',type=Path,default=Path('/tmp/ss-lua-research'))
    p.add_argument('--catalog',type=Path,default=Path('research/commands/reconciled-commands.json'))
    p.add_argument('--forms',type=Path,default=Path('research/commands/editor-prefab-forms.json'))
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--markdown',type=Path,required=True)
    a=p.parse_args();root=a.repo/'Lua/Game/UI/Avg'
    catalog=json.loads(a.catalog.read_text(encoding='utf8'))
    commit=subprocess.check_output(['git','-C',str(a.repo),'rev-parse','HEAD'],text=True).strip()
    if commit != catalog['repo_commit']:raise ValueError('catalog commit does not match source checkout')
    forms=json.loads(a.forms.read_text(encoding='utf8'))
    parser=Parser(Language(tree_sitter_lua.language())); cache={};output=[]
    for entry in catalog['commands']:
        binding=entry.get('runtime_binding'); handler=None
        if binding:
            owner=binding['controller']; method=binding['handler']; path=root/(owner+'.lua')
            if not path.is_file():
                handler={'status':'source_file_missing','expected_path':str(path.relative_to(a.repo))}
            else:
                if path not in cache:cache[path]=parse_functions(path,parser)
                item=cache[path].get(owner+':'+method)
                if item is None:
                    handler={'status':'method_not_found','path':str(path.relative_to(a.repo)), 'symbol':owner+':'+method}
                else:
                    node,body=item
                    block=next((c for c in node.named_children if c.type=='block'),None)
                    body_text=body[block.start_byte-node.start_byte:block.end_byte-node.start_byte].decode('utf8') if block else ''
                    reads=sorted({int(v) for v in re.findall(r'\btbParam\s*\[\s*(\d+)\s*\]',body_text)})
                    forwarded=sorted(set(re.findall(r':([A-Za-z_]\w*)\s*\(\s*tbParam\s*[,)]',body_text)))
                    handler={'status':'method_found','path':str(path.relative_to(a.repo)),
                        'symbol':owner+':'+method,'start_line':node.start_point.row+1,'end_line':node.end_point.row+1,
                        'function_sha256':sha(body),'lexical_tbParam_indices':reads,
                        'lexical_forwarded_tbParam_calls':forwarded}
        matching=[{'grid':f['grid'],'path':f['path'],'has_parse_component':f['has_parse_component'],'control_count':len(f['controls'])}
                  for f in forms['forms'] if f['name']==entry['name']]
        bubbles=[]
        if entry['name'] in ('SetBubble','SetBubbleUIType'):
            bubbles=[{'path':'Lua/Game/UI/AvgBubble/AvgBubblePanel.lua','symbol':'AvgBubblePanel:ParseAvgBubbleConfig'},
                     {'path':'Lua/Game/UI/AvgBubble/AvgBubbleCtrl.lua','symbol':'AvgBubbleCtrl:PopupBubble'}]
            for x in bubbles:
                path=a.repo/x['path']
                if path not in cache:cache[path]=parse_functions(path,parser)
                m=cache[path].get(x['symbol'])
                if not m:raise ValueError('bubble symbol missing: '+x['symbol'])
                x['start_line']=m[0].start_point.row+1;x['end_line']=m[0].end_point.row+1
        output.append({'name':entry['name'],'corpus_occurrences':entry['corpus_occurrences'],
            'fleeting_slice_occurrences':entry['fleeting_slice_occurrences'],'definition_line':entry['definition_line'],
            'editor_method_lines':entry['editor_method_lines'],'runtime_binding':binding,'runtime_handler':handler,
            'separate_bubble_player_evidence':bubbles,'editor_forms':matching})
    status=Counter((x['runtime_handler'] or {}).get('status','not_bound_in_main_player') for x in output)
    result={'schema':'avg-command-implementation-index-v1','repo_commit':commit,'catalog_sha256':sha(a.catalog.read_bytes()),
            'forms_sha256':sha(a.forms.read_bytes()),'counts':dict(sorted(status.items())), 'commands':output,
            'limits':'Static syntax locations, lexical parameter references and prefab-name joins; not behavior, completeness, reachability, engine fidelity or installed/source version equivalence. Bubble paths are separate-player evidence, not main dispatch bindings.'}
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    base='https://github.com/MakoStar/ss-lua/blob/'+commit+'/'
    lines=['# Command implementation index','',
       'Generated navigation for the checked source and prefab exports; not a behavioral or visual specification. '
       'Runtime paths are static bindings, and editor forms are name matches against a potentially different installed version.', '',
       '| Command | Main-player Lua method | Corpus rows | Demo rows | Editor forms |', '|---|---|---:|---:|---:|']
    for x in output:
        h=x['runtime_handler']; desc='—'
        if h and h['status']=='method_found':
            desc=f"[{h['symbol']}]({base}{h['path']}#L{h['start_line']})"
        elif h:desc=h['status']
        elif x['separate_bubble_player_evidence']:
            y=x['separate_bubble_player_evidence'][0];desc=f"[separate bubble parser]({base}{y['path']}#L{y['start_line']})"
        lines.append(f"| `{x['name']}` | {desc} | {x['corpus_occurrences']} | {x['fleeting_slice_occurrences']} | {len(x['editor_forms'])} |")
    lines.extend(['','Machine-readable details: [implementation-index.json](implementation-index.json). '
       'Parameter reads and forwarding are lexical hints and can miss aliases or dynamic behavior. '
       'Form counts do not establish working controls. Source story counts include repeated localizations.'])
    a.markdown.parent.mkdir(parents=True,exist_ok=True);a.markdown.write_text('\n'.join(lines)+'\n',encoding='utf8')
    print('Indexed',len(output),'commands:',dict(status))
    for x in output:
        if x['runtime_handler'] and x['runtime_handler']['status']!='method_found':print('UNRESOLVED',x['name'],x['runtime_handler'])

if __name__=='__main__':main()
