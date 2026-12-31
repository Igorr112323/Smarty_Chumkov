"""Reconstruct the L48 transformations without loading project modules or numeric predictors."""
import base64, io, struct, tokenize
from basis48 import *
ADDITION='471202610e9904d168d390fe4bc2912fc15a07238b29c59ed81c7e23f06a571f'
SPACES='f87ef0d45c202fc245aea798c61cefdb7d496e403b5d71d021813ad28af62f38'
ENTRY_BOUNDARY=b'@lru_cache(maxsize=1)\ndef _entry64():'
def registered():
    read(HERE/'plan-spaces.md',ADDITION)
    extra=strict(read(HERE/'spaces.json',SPACES))
    need(extra['source']==ANCHOR and extra['mode']=='full' and extra['owner']=='L48','supplement')
    for rel,digest in extra['pins'].items():known(rel,digest)
    s=witness(extra,'runtime/light48/estimates/combined/summary.json')
    report=witness(extra,'runtime/light48/estimates/combined/spaces.json')
    need(s['chosen']=='spaces' and s['receipts']['spaces']==extra['pins']['runtime/light48/estimates/combined/spaces.json'],'selection')
    need(s['versions']['raw']>595904>=s['versions']['spaces']==report['total'],'budget')
    return extra,report
def ast_eq(a,b):
    return ast.dump(ast.parse(a))==ast.dump(ast.parse(b))
def tokens(blob):
    source=io.StringIO(blob.decode('utf8'))
    return [(x.type,'indent' if x.type==tokenize.INDENT else x.string) for x in tokenize.generate_tokens(source.readline)]
def restore(src,meta,expected,*,prefix=False):
    need(meta['source']==expected and meta['applied'] is True and meta['result']==meta['candidate']==sha(src),'spaces_endpoints')
    offsets=inflated(base64.b64decode(meta['positions'],validate=True))
    need(len(offsets)==meta['gaps']*8 and 0<meta['gaps']<=meta['removed']<1_000_000,'spaces_size')
    rows=src.decode('utf8')
    ceiling=rows.index(ENTRY_BOUNDARY.decode()) if prefix else len(rows)
    delta=0
    offset=0
    pieces=[]
    for position,count in struct.iter_unpack('<II',offsets):
        need(offset<=position<=ceiling and 0<count<=meta['removed']-delta,'spaces_position')
        pieces.extend((rows[offset:position],' '*count))
        delta+=count
        offset=position
    pieces.append(rows[offset:])
    original=''.join(pieces).encode('utf8')
    need(sha(original)==expected and delta==meta['removed'] and original.count(b'\n')==meta['lines'],'spaces_source')
    need(tokens(original)==tokens(src) and ast_eq(original,src),'spaces_ast')
    if prefix:need(original[original.index(ENTRY_BOUNDARY):]==src[src.index(ENTRY_BOUNDARY):],'shared_prefix')
    need(set(meta['compiled'])=={'3.10.11','3.12.14'} and all(len(q)==2 and q[0]==q[1] for q in meta['compiled'].values()),'spaces_evidence')
    return original
def literal_calls(blob):
    main,=[x for x in ast.parse(blob).body if isinstance(x,ast.FunctionDef) and x.name=='transform']
    for line in main.body:
        if isinstance(line,ast.Expr) and isinstance(line.value,ast.Call):
            call=line.value
            if isinstance(call.func,ast.Name) and call.func.id in ('region','replace'):
                need(not call.keywords,'template_keywords')
                yield call.func.id,tuple(ast.literal_eval(q) for q in call.args)
def single(data,old,new):
    need(data.count(old)==1,'unique_patch')
    return data.replace(old,new)
def prescribed(a,path):
    return known(path,a['pins'][path])
def hot50(a,original):
    source=original.decode('utf8').split('\n')
    changes=list(literal_calls(prescribed(a,'runtime/hot50/change50.py')))
    need(len(changes)==10,'h50_count')
    last=len(source)+1
    for mode,(first,final,anchor,repl) in sorted(changes,reverse=True):
        need(mode=='replace' and 0<first<=final<last and anchor in source[first-1],'h50_bounds')
        source[first-1:final]=repl.strip('\n').split('\n')
        last=first
    output='\n'.join(source).encode()
    need(sha(output)==a['transforms']['H50'],'h50_output')
    return output
def hp49(a,compact):
    source=compact.decode('utf8')
    for mode,parts in literal_calls(prescribed(a,'runtime/hotplug49/change49.py')):
        if mode=='replace':source=single(source,*parts)
        else:
            start,end,body=parts
            i=source.index(start)
            j=source.index(end,i+len(start))
            source=source[:i]+body+source[j:]
    output=source.encode()
    need(sha(output)==a['transforms']['HP49'],'hp49_output')
    return output
def statement(tree,key):
    rows=[n for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id==key]
    need(len(rows)==1,'template_assignment')
    return ast.literal_eval(rows[0].value)
def span(text,node):
    lines=text.splitlines(keepends=True)
    start=min([node.lineno]+[x.lineno for x in getattr(node,'decorator_list',[])])
    return ''.join(lines[start-1:node.end_lineno])
def defs(tree):
    return {n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
def linkage(a,h,side,expanded,bridge):
    # Reverse the namespace capture from the received product. Compare the entire
    # implementation and facade to HP49, including text outside function bodies.
    need(sha(expanded)==a['transforms']['product'],'link_source')
    need(sha(bridge)==a['transforms']['plugin'],'link_bridge')
    src=expanded.decode()
    gate='\n@lru_cache(maxsize=1)\ndef _runtime48():\n from types import SimpleNamespace\n'
    body,separator,inner=src.partition(gate)
    footer=' return SimpleNamespace(**locals())\n'
    need(separator and inner.endswith(footer),'link_naming')
    lines=inner[:-len(footer)].splitlines(keepends=True)
    need(all(not row.strip() or row.startswith(' ') for row in lines),'link_indent')
    implementation=''.join(row[1:] if row.strip() else row for row in lines)
    prefix,section=side.decode().split('def _xx_factory64(',1)
    expected=single('def _xx_factory64('+section,'from .product import _rt64_compile,_L64\n','')
    need(expected==implementation,'link_implementation')
    tree=ast.parse(implementation)
    full=ast.parse(expanded)
    runtime=defs(full)['_runtime48']
    need([ast.dump(x) for x in tree.body]==[ast.dump(x) for x in runtime.body[1:-1]],'link_ast')
    need(not any(isinstance(n,(ast.Nonlocal,ast.Global)) for n in ast.walk(tree)),'link_scope')
    exports=set(defs(tree))
    exports.update(n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store) and n.col_offset==0)
    exports.update(alias.asname or alias.name for node in tree.body if isinstance(node,(ast.Import,ast.ImportFrom)) for alias in node.names)
    facade=prefix+'from .product import _runtime48,_rt64_compile,_L64\n_implementation48=_runtime48()\n'
    facade+=''.join(name+'=_implementation48.'+name+'\n' for name in sorted(exports))
    need(facade.encode()==bridge and {'infer64','infer_channels64'}<=set(defs(ast.parse(bridge))),'facade')
    ownership=['_adjust_factory64','_xx_factory64','drop196','switch38','switch38']
    links=re.findall(r'(\w+)=_runtime48\(\)\.(\w+)',body)
    need(sorted(k for k,v in links if k==v)==ownership and len(links)==len(ownership),'direct_calls')
    body=re.sub(r'(\w+)=_runtime48\(\)\.(\w+)',lambda m:'from .plugin64 import '+m[1],body)
    conv=statement(ast.parse(prescribed(a,'runtime/light48/change48.py')),'_CONV')
    hs=h.decode()
    freeze=next(x for x in ast.walk(ast.parse(hs)) if isinstance(x,ast.FunctionDef) and x.name=='frozen')
    loop=next(x for x in ast.walk(ast.parse(hs)) if isinstance(x,ast.For) and 'values[i]=frozen(values[i])' in span(hs,x)
              and x.end_lineno==x.lineno)
    ref=single(single(hs,span(hs,freeze),''),span(hs,loop),conv)
    need(body==ref,'link_h50')
    need(not any(isinstance(x,ast.ImportFrom) and x.module=='plugin64' for x in ast.walk(full)),'live_import')
    need({'_entry64','_runtime48','verify','verify_fold'}<=set(defs(full)),'client_api')
    return dict(implementation=sha(implementation.encode()),exports=len(exports),assignments=ownership,
                facade=sha(bridge),impl_owner='spanver.product._runtime48',preserved_compatibility='spanver.plugin64')
def share51(a,old,new,previous,expanded):
    need(sha(new)==a['transforms']['S51'] and len(new)==41385,'shared_full')
    need(sha(old)=='df8664e0a535644f78a84ef103f3b9bc32e7fbe43d77676cd0d84d50a1159f10','shared_parent')
    script=ast.parse(prescribed(a,'runtime/share51/share51.py'))
    refs=[witness(a,'runtime/share51/source01/'+version+'.json')['modes']['full'] for version in ('3.10.11','3.12.14')]
    need(refs[0]==refs[1] and refs[0]['sha256']==sha(new),'s51_witness')
    script_order=statement(script,'EXTRA')
    source=old.decode()
    raw=source.splitlines()
    chunks=[statement(script,'HEAD'),statement(script,'BIND')]
    blocks=defs(ast.parse(old))
    retained=bound=0
    for label,expected in script_order.items():
        item=refs[0]['sections'][label]
        key='_lib_'+label
        fn='_assemble_'+label
        f=blocks[fn]
        need(not item['missing'] and set(item['retained'])==set(expected.split()),'s51_exports')
        chunks.extend(['','def '+fn+'():'])
        if not item['retained']:
            chunks.append('    return _common51.'+key)
        else:
            chunks.append('    _c51 = _common51.'+key)
            chunks.extend('    '+x+' = _c51.'+x for x in item['bound'])
            nodes={(x.lineno,x.end_lineno):x for x in f.body}
            for pair in item['sections']:
                node=nodes[tuple(pair)]
                need(node is not f.body[-1],'s51_section')
                chunks.extend(span(source,node).splitlines())
            chunks.append('    return _Namespace(**vars(_c51), '+', '.join(x+'='+x for x in item['retained'])+')')
        chunks.append(key+' = '+fn+'()')
        retained+=len(item['retained'])
        bound+=len(item['bound'])
    tail=source[source.index('"""Local inference.'):source.index('from contextvars import ContextVar')]
    chunks.extend(['',tail.rstrip(),''])
    need('\n'.join(chunks).encode()==new,'s51_replay')
    ref=lambda program:span(program.decode(),defs(ast.parse(program))['_entry64']).encode()
    need(ref(previous)==ref(expanded),'s51_product')
    return dict(mode='full',entry=sha(new),source=sha(old),shared=sha(ref(previous)),
                sections=len(script_order),retained=retained,bound=bound,omitted=0)
def inverse_sv26(raw):
    # Integer indexing and byte transposition. Floats never pass through a converter.
    need(len(raw)==71459 and raw[:5]==b'SV26\2' and int.from_bytes(raw[5:9],'little')==3211,'sv26_header')
    features=raw[3220:4667]
    split=raw[16243:25779]
    need(len(set(split)-{0,1})==0 and sum(split)==4568,'sv26_mask')
    def row(start,n,width,index):
        need(0<=index<n,'sv26_index')
        return bytes(raw[start+n*i+index] for i in range(width))
    out=bytearray(b'SV26\1'+raw[5:3220])
    pos=links=values=0
    for _ in range(400):
        count=0
        waiting=[None]
        columns=[[] for _ in range(5)]
        while waiting:
            parent=waiting.pop()
            need(pos<9536,'sv26_traversal')
            if parent is not None:
                col,ix=parent
                columns[col][ix]=struct.pack('<h',count)
            columns[4].append(row(34915,9136,4,values) if count else bytes(4))
            values+=int(count!=0)
            k=split[pos]
            if k:
                need(links<4568,'sv26_link')
                index=struct.unpack_from('<H',raw,25779+2*links)[0]
                links+=1
                need(index<1447,'sv26_key')
                cell=[bytes((features[index],0)),None,None,row(4667,1447,8,index)]
                waiting.extend([(2,count),(1,count)])
            else:cell=[bytes(2),b'\xff\xff',bytes(2),bytes(8)]
            for idx,x in enumerate(cell):columns[idx].append(x)
            pos+=1
            count+=1
        out.extend(count.to_bytes(4,'little'))
        out.extend(b''.join(x for part in columns for x in part))
    need((pos,links,values,len(out))==(9536,4568,9136,176468),'sv26_total')
    return bytes(out)
def recover_asset(a,old,body,packed,reader):
    evidence=witness(a,'runtime/light48/v26-results/first/complete.json')['control']
    need(sha(old)==evidence['input'] and sha(body)==evidence['source'],'sv26_parent')
    need(sha(packed)==a['transforms']['SV26']==evidence['output'],'sv26_container')
    need(sha(reader)==a['transforms']['reader']==evidence['decoder'],'sv26_decoder')
    raw=inflated(packed)
    need(sha(raw)==evidence['planes'],'sv26_planes')
    archive=inverse_sv26(raw)
    need(archive==inflated(old) and sha(archive)==evidence['raw'],'sv26_roundtrip')
    need(zlib.compress(archive,9)==old,'sv26_repack')
    decoder=statement(ast.parse(prescribed(a,'runtime/light48/v26.py')),'EXPAND')
    insert=decoder.replace('__INPUT__',sha(raw)).replace('__OUTPUT__',sha(archive))
    marker=b'    raw = zlib.decompress(data)\n'
    expected=single(body,marker,marker+b"    if raw.startswith(b'SV26\\2'):raw=_expand48(raw)\n")
    need(reader==(expected.rstrip()+b'\n\n'+insert.encode()),'sv26_reader')
    return dict(trees=400,nodes=9536,branches=4568,indices=1447,old_sha=sha(old),new_sha=sha(packed),
                raw_sha=sha(archive),bytes=len(archive),legacy_zlib_bytes=len(old),encoded_bytes=len(packed),
                decoder=sha(reader),stream_exact=True,repacked_exact=True)
def controls(a):
    versions=['3.10.11','3.12.14']
    h=witness(a,'runtime/hot50/check01/complete.json')
    need(h['public_match'] and h['matched_per_interpreter'] and not h['internal_differences'],'h50_record')
    hp=[]
    for version,code in zip(versions,['310','312']):
        r=witness(a,'runtime/hotplug49/test'+code+'.json')
        need(r['python']==version and r['result']=='pass' and r['registration_sha']==a['pins']['runtime/hotplug49/registration.json'],'hp49_record')
        need(r['sizes']['changed']['sha256']==a['transforms']['HP49'],'hp49_digest')
        hp.append(r['binary64'])
    simultaneous=witness(a,'runtime/hotplug49/cross-summary.json')
    need(simultaneous['discrete_same'] and simultaneous['total']==hp[0]==hp[1],'hp49_discrete')
    return dict(prior_only=True,interpreters=versions,within_interpreter=True,between_interpreters_bitwise=False,
                between_interpreters_discrete_equal=True,peak=max(simultaneous['peak_by_label'].values()))
def recover_parent(a,before,rec):
    lexical=rec['l47']['lexical'][PLUG]
    restored=restore(before[PLUG],lexical,a['pins']['runtime/light48/reference/plugin64.py'])
    need(before[PROD]==prescribed(a,'runtime/light48/reference/product.py') and
         restored==prescribed(a,'runtime/light48/reference/plugin64.py'),'original_sources')
    return restored
def new_delta(a,before,after,record):
    need(set(before)==set(after) and {k for k in before if before[k]!=after[k]}==set(a['changed']),'parent_delta')
    need(set(record['files'])==set(a['changed']),'proposal')
    for k,row in record['files'].items():
        need(len(after[k])==row['bytes'] and sha(after[k])==row['source'],'member_precommit')
def proof(a,extra,report,before,rec,after):
    evidence=controls(a)
    new_delta(a,before,after,report)
    restored=recover_parent(a,before,rec)
    h=hot50(a,before[PROD])
    side=hp49(a,before[PLUG])
    lexical=report['lexical']
    need(lexical['gaps']==extra['gaps'] and lexical['removed']==extra['removed'],'space_record')
    need(len(after[PROD])==extra['bytes'] and sha(after[PROD])==extra['packed'],'packed_source')
    raw=restore(after[PROD],lexical,extra['original'],prefix=True)
    binding=linkage(a,h,side,raw,after[PLUG])
    common=share51(a,before[ENTRY],after[ENTRY],before[PROD],raw)
    sv26=recover_asset(a,before[V26],before[TREE],after[V26],after[TREE])
    return dict(prior=evidence,parent_plugin=sha(restored),H50=sha(h),HP49=sha(side),binding=binding,shared=common,
                sv26=sv26,source=sha(raw),physical=sha(after[PROD]),map=stamp(lexical),removed=lexical['removed'],
                gaps=lexical['gaps'],changed=a['changed'],unchanged=len(before)-len(a['changed']))
