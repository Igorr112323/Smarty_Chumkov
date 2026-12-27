"""Build transparent arithmetic and text-processing optimizations over the frozen portable sources."""
from funcbase63 import *
from static63 import signed,genpyc,extract
from compiler63 import write_once
import ast,textwrap,inspect,types,stat
XR='0e8b2469128807fe55a5c5d834935e2b898904b4acc0a678895615816066a0aa'
ROOTS=RUN/'engineering/unicode-optimized'
TRIALS=('Y','AA','AF','AG','AH','AI','Q')
ASSET=CODE/'looptpl63.py'
def splitfunc(text):
    a=ast.parse(text)
    return {n.name:'\n'.join(text.splitlines()[n.lineno-1:n.end_lineno]) for n in a.body if isinstance(n,ast.FunctionDef)}
def functions(s):
    for v in ast.parse(s).body:
        if isinstance(v,ast.FunctionDef):
            if v.name.startswith('_assemble_'):
                for k in v.body:
                    if isinstance(k,ast.FunctionDef):yield v.name,k
            else:yield 'outer',v
def material(s,tag):
    def units():
        for n,node in functions(s):yield n,node
    template=splitfunc(ASSET.read_text('utf8'))
    replace=[];operations=[]
    lines=s.splitlines(True)
    for mod,n in units():
        old=textwrap.dedent(''.join(lines[n.lineno-1:n.end_lineno]))
        off=n.col_offset
        name=n.name
        region=mod.removeprefix('_assemble_')
        ops=[]
        if name=='_segments' and region=='ground':
            assert 'Never split a protocol token' in old
            body=template['_walk_segments']+'\n'+template['_segments']
        elif name=='analyze' and region=='outer':
            body=old.replace('def analyze(','def _analyze_once(')+'\n'+template['analyze']
        elif name=='number' and region=='facts':
            assert "x.lstrip('+-')" not in old and 'frac' in old and 'k' in old
            body=old.replace('def number(','def _general_number(')+'\n'+template['number']
        elif name=='unit' and region=='scope':
            assert '_UNITS' in old
            body=template['_words_to_tables']+'\n_month_table,_unit_table=_words_to_tables()\n'+template['unit']
        elif name=='month' and region=='scope':
            assert '_MONTHS' in old
            body=template['month']
        elif name=='channels' and region in ('ground','outer') and 'Exact normalized attention' in old:
            assert 'range(5)' in old
            body=template['channels']
        elif name=='ratio' and region=='dual':
            assert 'logprob' in old
            body=template['_log_values']+'\n'+template['ratio']
        elif name=='_next_counts' and region in ('ground','outer'):
            new=[]
            for row in old.splitlines():
                if 'al=' in row.replace(' ','') and 'min(2,i)' in row.replace(' ',''):
                    row='            al = (i if i < 2 else 2) + (size-i-1 if i+3>size else 2) + 1'
                elif 'dl=' in row.replace(' ','') and 'min(2,j)' in row.replace(' ',''):
                    row='            dl = (j if j < 2 else 2) + (n-j-1 if j+3>n else 2) + 1'
                new.append(row)
            body='\n'.join(new)
            assert 'al = (i if' in body and 'dl = (j if' in body
        else:continue
        replace.append((n.lineno-1,n.end_lineno,textwrap.indent(body,' '*off)+'\n'))
        operations.append([region,name])
    for low,high,text in reversed(replace):lines[low:high]=[text]
    edited=''.join(lines)
    if tag=='entry63.py':
        assert ['ground','_segments'] in operations and ['outer','analyze'] in operations
        edited+="\nfrom contextvars import ContextVar\n_seg_request = ContextVar('local_segment_view',default=None)\n"
    compile(edited,tag,'exec')
    return edited,operations
def control_zip(p):
    with zipfile.ZipFile(p) as z:
        assert not z.testzip()
        return {k:z.read(k) for k in z.namelist()}
def compile_set(it,patch=material):
    a=archive(it)
    assert sha(a)==it['sha256']
    data=control_zip(a)
    changes={}
    updated={}
    for short in ('entry63.py','product.py'):
        key='spanver/'+short
        text,changes[short]=patch(data[key].decode('utf8'),short)
        data[key]=updated[key]=text.encode('utf8')
    if it['precompiled']:
        byte=genpyc(updated)
        assert len(byte)==2 and set(byte)<=data.keys()
        updated.update(byte)
        data.update(byte)
    sha_old=control_zip(a)
    assert {key for key in data if data[key]!=sha_old[key]}==set(updated)
    out=signed(data)
    assert set(data)==set(sha_old) and all(sha_old[k]==v for k,v in data.items() if k not in updated and k!='SHA256SUMS.txt')
    return dict(numerical=it['numerical_config'],weights=it['raw_weights'],model=it['model_sha256'],
                original=it['sha256'],sha256=hashlib.sha256(out).hexdigest(),
                bytes=len(out),operations=changes,files=len(data),
                changes={k:hashlib.sha256(v).hexdigest() for k,v in updated.items()},
                manifest=hashlib.sha256(data['SHA256SUMS.txt']).hexdigest()),out
def location(it,version):
    if version=='base':return archive(it),unpacked(it)
    root=ROOTS/version/it['name']
    return root/'spanver-0.4.0.zip',root/'app'
def proof(it,version):
    p,u=location(it,version)
    info=read(p.parent/'meta.json') if version!='base' else it
    assert info['sha256']==sha(p) and info['files']==verify_directory(p,u,info['sha256'])
    if version!='base':
        assert info['stage']==it['stage'] and info['original']==it['sha256'] and info['name']==it['name']
        assert info['model']==it['model_sha256']==sha(u/'spanver/compact63.dat')
        assert info['calibration']==it['share_calibration']==sha(u/'spanver/share_calibration.json')
        assert info['web']==it['web']==sha(u/'spanver/web.py')
    return info
def compile_pair(it,version='E1',patch=material,extra={}):
    assert plan('runtime')==XR and version in ('E1','E2')
    proof(it,'base')
    path,directory=location(it,version)
    data=dict(version=version,program=sha(Path(__file__)),transforms=sha(ASSET),plan=XR,
            name=it['name'],stage=it['stage'],web=it['web'],calibration=it['share_calibration'],extra=extra)
    if (path.parent/'meta.json').is_file():
        saved=proof(it,version)
        assert all(data[k]==saved[k] for k in data)
        return saved
    rep1,z1=compile_set(it,patch)
    rep2,z2=compile_set(it,patch)
    assert rep1==rep2 and z1==z2
    write_once(path,z1)
    extract(z1,directory)
    meta=lock(path.parent/'meta.json',dict(data,utc=now(),identical=True,**rep1))
    print(it['name'],version,'verified zip',meta['bytes'],meta['sha256'][:20],flush=True)
    return proof(it,version)
def main():
    from compat63 import catalog
    if sys.argv[1:]==['--selected']:items=[selected()[0]]
    else:
        assert not sys.argv[1:]
        items=[catalog(s)[0] for s in TRIALS]
    for item in items:
        compile_pair(item)
if __name__=='__main__':main()
