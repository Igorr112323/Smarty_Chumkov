"""C65.2 whitespace token records, independent reduction and ABI comparison."""
from integrity65 import *
from itertools import zip_longest
ROW=struct.Struct('<II5d')
SCHEMA='compact-align65-whitespace-v1'
CHANNELS=('entropy','attention','cosine','novelty','paired')
ATTRS=('tokens','token_feature_means','token_feature_schema')
ABS=1e-10
def vector(v):
    return type(v) in (tuple,list) and len(v)==5 and all(type(q) in (int,float) and math.isfinite(q) for q in v)
def validate_features(meta,a):
    need(meta['token_feature_schema']==SCHEMA and type(meta['tokens']) is int and meta['tokens']==len(a.split()),'feature schema or count')
    need(type(meta['token_feature_means']) is list and vector(meta['token_feature_means']),'five numeric means')
def paired_tokens(a,records,dump=None):
    partial=[]
    block=[]
    count=0
    def fold():
        partial.append([math.fsum(seq) for seq in zip(*block,strict=True)])
        block.clear()
    for word,item in zip_longest(re.finditer(r'\S+',a),records):
        need(word is not None and item is not None,'token tape length')
        lo,hi,values=item
        need(type(lo)==type(hi)==int and (lo,hi)==(word.start(),word.end()-1),'Unicode token positions')
        need(vector(values),'five finite per token')
        if dump is not None:dump.write(ROW.pack(lo,hi,*values))
        block.append(values)
        count+=1
        if len(block)==256:fold()
    if block:fold()
    need(count==len(a.split()) and count>0,'token count')
    means=[math.fsum(x)/count for x in zip(*partial,strict=True)]
    return dict(tokens=count,token_feature_means=means,token_feature_schema=SCHEMA)
def parse_rows(data):
    need(len(data)%ROW.size==0,'token tape size')
    for t in ROW.iter_unpack(data):
        yield t[0],t[1],t[2:]
def check_tape(raw,a,meta):
    validate_features(meta,a)
    summary=paired_tokens(a,parse_rows(raw))
    need(js(summary)==js({k:meta[k] for k in ATTRS}),'means from archived per-token features')
    return summary
def describe(mod,a,d,path):
    need(tuple(mod.FEATURE_NAMES)==CHANNELS and mod.SCHEMA==SCHEMA,'feature ordering')
    summary=mod.summary(a,d)
    need(type(summary) is dict and set(summary)==set(ATTRS),'summary field names')
    validate_features(summary,a)
    out=io.BytesIO()
    exact=paired_tokens(a,mod.iter_tokens(a,d),out)
    need(js(exact)==js(summary),'iter_tokens versus feat65.summary')
    raw=out.getvalue()
    body=put(path,raw)
    return summary,dict(tokens=exact['tokens'],values=exact['tokens']*5,size=len(raw),sha256=body)
def strict_nonfeature(v):
    # Preserve schema, count and all other fields, including all span data.
    other={**v,'meta':{k:x for k,x in v['meta'].items() if k not in ('elapsed_ms','token_feature_means')}}
    return js(other)
def compare_abi(root,refs):
    if not {'zip310','zip312'}<=set(refs):
        return dict(checked=False,required=False,absolute_tolerance=ABS,passed=None)
    left,right=(root/('direct-'+k) for k in ('zip310','zip312'))
    keys=refs['zip310']['rows']
    need(set(keys)==set(refs['zip312']['rows']),'ABI keys')
    field_count=0
    changed=0
    mean_changes=0
    token_files=0
    unequal=0
    exact_except_features=True
    positions_equal=True
    max_value=0.
    max_mean=0.
    for k in keys:
        x,y=[read(t/(k+'.json')) for t in (left,right)]
        # Same product response in both ABIs, except the two explicitly named fields.
        exact_except_features&=strict_nonfeature(x)==strict_nonfeature(y)
        unequal+=int(keys[k]['stable']!=refs['zip312']['rows'][k]['stable'])
        for a,b in zip(x['meta']['token_feature_means'],y['meta']['token_feature_means'],strict=True):
            diff=abs(a-b)
            max_mean=max(max_mean,diff)
            mean_changes+=int(diff!=0)
        u,v=[local(t/(k+'.tokens.bin')) for t in (left,right)]
        token_files+=int(u!=v)
        for a,b in zip(ROW.iter_unpack(u),ROW.iter_unpack(v),strict=True):
            positions_equal&=a[:2]==b[:2]
            for j in range(2,7):
                d=abs(a[j]-b[j])
                max_value=max(max_value,d)
                field_count+=1
                changed+=int(d!=0)
    return dict(checked=True,required=True,absolute_tolerance=ABS,relative_tolerance=0,
                passed=bool(exact_except_features and positions_equal and max_mean<=ABS and max_value<=ABS),
                positions_equal=bool(positions_equal),nonfeature_fields_equal=bool(exact_except_features),
                tokens=field_count//5,features=field_count,different_channels=changed,
                feature_files_different_bytes=token_files,unequal_stable_outputs=unequal,means_different=mean_changes,
                max_mean_abs_diff=max_mean,max_value_abs_diff=max_value)
def call_order(observed):
    required=('select','transform','estimate','route','attach','summary')
    return (len(observed)==len(required) and set(observed)==set(required) and
            observed.index('select')<observed.index('transform')<observed.index('attach') and
            observed.index('transform')<observed.index('summary'))
