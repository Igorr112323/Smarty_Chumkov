"""Static paired33 decoder and authenticated F29 to F41 source audit. Never imports product code or compiles archive regexps."""
import ast,copy,json,struct
from identity4 import known,js,need,sha
from format3 import uncompressed,WORDS as LEGACY_WORDS
RESOURCE='3b91cce93d020c5c55510dede62d5f9f12448db7563493bb1ad6b9bd78b180c2'
TEMPLATE='45de0ff7243e566fe37888d50ed930e71d3a5843125eb9f33007ef45d8c0eec3'
F29='91f351b39d54bec021bf5778f09f353e7b286d099f48d39a767776ae1f66ea8c'
F41='d1913ae9688bd6f5f4821f284d190b312e282e9bac7aa7f269235d79969c62b8'
WORDS='48085ee3665df8ed3194e5f08f783056acef9d96dc749767bdee38ec36a6847d'
KEYS='b8d84e781112ef7b5ec61633f349e5f7ae4ab89c483029e2a294aca986f9ab33'
LITERALS='cd754ec21798267a855e3d0afbcee4f8a3de9e95b436e3e7885a458d9ad054a0'
EXPANDED='1b3e528849aef5fff5e4c9572a516528eea4b83570698122b4ecc2e6957e7dee'
FIELDS=('_END','_NUM','_RISK','_NEG','_PORTION','_WORD_NUMBER','_UNITS')
def canonical(x):return js(x,sort=False)
def prefix(raw):
    n=int.from_bytes(raw[:4],'little')
    need(0<n<len(raw)-4,'asset_header')
    header=raw[4:4+n]
    fields=json.loads(header)
    need(type(fields) is list and len(fields)==3 and all(type(x) is list for x in fields),'asset_lists')
    need(canonical(fields)==header,'asset_encoding')
    return fields,raw[4+n:],sha(header)
def template():
    return known('runtime/light33/template/runtime64.z',TEMPLATE)
def decode(wire,keys):
    # Read dictionary entries individually as four little-endian bytes, then restore paired runs.
    n=int.from_bytes(wire[:4],'little')
    need(n==26951 and len(wire)>=n+4+2048,'paired_count')
    ids=wire[4:4+n]
    escape=ids.count(255)
    table=wire[4+n:]
    need(escape==306 and len(table)==2048+escape*8,'paired_size')
    vectors=[]
    for abi in range(2):
        rows=[bytes(table[abi*1024+j*256+idx] for j in range(4)) for idx in range(255)]
        start=2048+abi*4*escape
        pos=start
        buf=bytearray()
        for idx in ids:
            if idx==255:
                buf.extend(table[pos:pos+4])
                pos+=4
            else:buf.extend(rows[idx])
        need(pos==start+4*escape and len(buf)==4*n,'paired_sparse')
        vectors.append(bytes(buf))
    old=bytearray()
    offset=0
    for q in keys:
        need(type(q) is list and len(q)==9,'paired_record')
        slot,flags,final,groups,names,lookup,at,n1,n2=q
        need(all(type(x) is int and x>=0 for x in (slot,flags,final,groups,at,n1,n2)),'paired_integers')
        need(slot<155 and type(names) is list and type(lookup) is list and len(lookup)==groups+1,'paired_group')
        need(at==offset*2 and n1==n2 and n1>0 and n1%4==0 and offset+n1<=4*n,'paired_offsets')
        for stream in vectors:old.extend(stream[offset:offset+n1])
        offset+=n1
    need(offset==4*n and len(old)==53902*4,'paired_length')
    need(sha(old)==WORDS,'paired_words')
    return bytes(old),{tag:{'words':len(v)//4,'sha256':sha(v)}for tag,v in zip(('310','312'),vectors,strict=True)}
def parsed(packed):
    raw=uncompressed(packed,'asset_stream')
    (values,keys,bind),wire,header=prefix(raw)
    need((len(values),len(keys),len(bind))==(155,86,43),'table_dimensions')
    words,abi=decode(wire,keys)
    need(all(type(i) is int and 0<=i<75 for i in bind),'table_aliases')
    need(sha(canonical(keys))==KEYS and sha(canonical(values))==LITERALS,'table_identifiers')
    base=uncompressed(template(),'base_stream')
    (v0,k0,b0),w0,_=prefix(base)
    need(len(w0)==43826*4 and sha(w0)==LEGACY_WORDS and words[:len(w0)]==w0,'legacy_words')
    need(matches_template(values,keys,v0,k0) and b0==bind,'legacy_rows')
    need(len(raw)==89023 and sha(raw)==EXPANDED and sha(packed)==RESOURCE,'asset_payload')
    return values,keys,bind,dict(format='paired33',words=53902,word_sha=WORDS,native_by_abi=abi,
          legacy_words=43826,keys=86,bindings=43,values=155,payload=RESOURCE,bytes=len(packed),
          older_payload=TEMPLATE,header_sha=header,template_expressions=75,added=11)
def matches_template(values,keys,old_values,old_keys):
    return (values[:144]==old_values and keys[:75]==old_keys and
            all(type(values[q[0]]) is str for q in keys) and len({(values[q[0]],q[1]) for q in keys})==86)
def runtime_table(packed):return parsed(packed)[3]
def old_expressions(src):
    nodes={}
    rows={}
    for a in ast.parse(src).body:
        if not isinstance(a,ast.Assign) or len(a.targets)!=1:continue
        key=getattr(a.targets[0],'id','')
        if key not in FIELDS:continue
        need(key not in nodes,'duplicate_regex')
        nodes[key]=a
        expr=a.value
        if key=='_UNITS':
            need(isinstance(expr,ast.Call) and ast.unparse(expr.func)=='tuple' and len(expr.args)==1 and not expr.keywords,'units_tuple')
            gen=expr.args[0]
            need(isinstance(gen,ast.GeneratorExp) and len(gen.generators)==1,'units_generator')
            loop=gen.generators[0]
            need(not loop.ifs and not loop.is_async and ast.unparse(loop.target)=='p','units_iterator')
            pieces=ast.literal_eval(loop.iter)
            need(type(pieces) is tuple and len(pieces)==5 and all(type(p) is str for p in pieces),'units_strings')
            expr=gen.elt
            pattern=expr.args[0]
            need(isinstance(pattern,ast.BinOp) and isinstance(pattern.op,ast.Add) and isinstance(pattern.left,ast.BinOp)
                 and isinstance(pattern.left.op,ast.Add) and ast.unparse(pattern.left.right)=='p','units_concat')
            left,right=ast.literal_eval(pattern.left.left),ast.literal_eval(pattern.right)
            values=[left+p+right for p in pieces]
        else:values=[ast.literal_eval(expr.args[0])]
        need(isinstance(expr,ast.Call) and ast.unparse(expr.func)=='re.compile' and not expr.keywords and len(expr.args) in (1,2),'regex_call')
        if len(expr.args)==2:need(ast.unparse(expr.args[1])=='re.I','regex_flag')
        rows[key]=[(value,2 if len(expr.args)==2 else 0) for value in values]
    need(tuple(rows)==FIELDS and sum(map(len,rows.values()))==11,'regex_assignments')
    return nodes,rows
def placement(program,values,keys,caller=None):
    src=known('edits/adjust.py',F29)
    updated=known('edits41/adjust.py',F41)
    prefix=b'def adjust64('
    branch=b'def _many('
    need(src.count(prefix)==updated.count(prefix)==updated.count(branch)==1 and branch not in src,'edit_shape')
    need(src[:src.index(prefix)]==updated[:updated.index(branch)],'edit_prefix')
    originals,regexes=old_expressions(src)
    tree=ast.parse(program)
    targets=[node for node in ast.walk(tree) if isinstance(node,ast.FunctionDef) and node.name=='_adjust_factory64']
    need(len(targets)==1 and ast.unparse(targets[0].body[-1])=='return adjust64','edit_factory')
    block=copy.deepcopy(targets[0].body[:-1])
    mapped={}
    slot=144
    for i,stmt in enumerate(block):
        if not isinstance(stmt,ast.Assign) or len(stmt.targets)!=1:continue
        key=getattr(stmt.targets[0],'id','')
        if key not in FIELDS:continue
        items=stmt.value.elts if isinstance(stmt.value,ast.Tuple) else [stmt.value]
        need(len(items)==len(regexes[key]) and key not in mapped,'slot_count')
        mapped[key]=[]
        for expr,(pattern,flag) in zip(items,regexes[key],strict=True):
            need(isinstance(expr,ast.Call) and ast.unparse(expr.func)=='_rt64_compile' and len(expr.args)==2 and not expr.keywords,'slot_reader')
            need(ast.unparse(expr.args[0])=='_L64['+str(slot)+']' and ast.literal_eval(expr.args[1])==flag,'slot_address')
            need(values[slot]==pattern and keys[75+slot-144][:2]==[slot,flag],'slot_expression')
            mapped[key].append([slot,flag])
            slot+=1
        block[i]=originals[key]
    need(slot==155 and tuple(mapped)==FIELDS,'slot_sequence')
    restored=ast.Module(body=block,type_ignores=[])
    need(ast.dump(restored)==ast.dump(ast.parse(updated)),'edit_recovery')
    converted=src.decode().splitlines(keepends=True)
    for key,items in mapped.items():
        node=originals[key]
        row=','.join('_rt64_compile(_L64[%d],%d)'%tuple(x) for x in items)
        converted[node.lineno-1]=key+'='+('('+row+')' if len(items)>1 else row)+'\n'
        for j in range(node.lineno,node.end_lineno):converted[j]=''
    expected=''.join(converted).encode('utf-8')
    previous=expected
    expected=previous[:previous.index(prefix)]+updated[updated.index(branch):]
    need(previous==expected[:expected.index(branch)]+src[src.index(prefix):],'edit_inverse')
    body=ast.Module(body=targets[0].body[:-1],type_ignores=[])
    need(ast.dump(body)==ast.dump(ast.parse(expected)),'edit_transformation')
    scope=ast.parse(caller) if caller is not None else tree
    expected_call=ast.dump(ast.parse('_adjust_factory64()(d, a, intervals, events)',mode='eval').body)
    invocations=[expr for expr in ast.walk(scope) if isinstance(expr,ast.Call) and isinstance(expr.func,ast.Call)
                 and getattr(expr.func.func,'id','')=='_adjust_factory64']
    need(len(invocations)==1 and ast.dump(invocations[0])==expected_call,'edit_call')
    need(sum(isinstance(n,ast.Call) and getattr(n.func,'id','')=='_adjust_factory64' for n in ast.walk(scope))==1,'edit_invocation')
    aliases=[(n.module,n.level,a.asname) for n in ast.walk(scope) if isinstance(n,ast.ImportFrom) for a in n.names if a.name=='_adjust_factory64']
    if caller is not None:
        need(aliases==[('plugin64',1,None)] and not any(isinstance(t,ast.FunctionDef) and t.name=='_adjust_factory64' for t in ast.walk(scope)),'edit_binding')
        need(not any(isinstance(t,ast.Call) and getattr(t.func,'id','')=='_adjust_factory64' for t in ast.walk(tree)),'edit_site')
        data=[(n.module,n.level,a.name,a.asname) for n in tree.body if isinstance(n,ast.ImportFrom) for a in n.names if a.name in ('_rt64_compile','_L64')]
        need(sorted(data)==[('product',1,'_L64',None),('product',1,'_rt64_compile',None)],'edit_imports')
    else:need(not aliases,'edit_local')
    need([ast.unparse(a) for a in targets[0].decorator_list]==['lru_cache(maxsize=1)'],'edit_cache')
    return dict(source=F41,predecessor=F29,legacy_conversion=sha(previous),converted=sha(expected),slots=mapped,identical_recovery=True)
def validate(packed,program,asset,native,predicted,caller=None):
    values,keys,bind,details=parsed(packed)
    evidence=placement(program,values,keys,caller)
    need(evidence==predicted['paired_edits'] and evidence['slots']==native['added'],'edit_proof')
    need(asset['format']==native['format']=='paired33' and asset['payload']==RESOURCE and asset['template']==native['source']==TEMPLATE,'native_origin')
    need(asset['bytes']==len(packed) and asset['words']==native['words']==53902 and asset['bound']==bind,'native_shape')
    need(asset['keys']==native['programs']==86 and asset['unique']==155 and asset['word_sha']==native['original_sha256']==WORDS,'native_sizes')
    need(asset['table']==KEYS and asset['literal_sha']==LITERALS and native['raw']==EXPANDED and native['head_sha256']==details['header_sha'],'native_tables')
    need(sha(canonical([(values[k[0]],k[1]) for k in keys]))==native['static'],'native_patterns')
    need([native['compilers'][version]['abi'] for version in ('3.10.11','3.12.14')]==asset['signatures'],'native_abi')
    need([s[2] for s in asset['signatures']]==['cpython-310','cpython-312'],'native_version')
    return values,details,evidence
