"""Verifiable comparisons of two predictor entry points on invented data only."""
from pathlib import Path
import sys,datetime,hashlib,itertools,json,zlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import digest,read,csvbytes,filehash,check_totals
from pathproof63 import longrows
from paircalc63 import gen,recount63,protocol,input_records
REG='a4d76b64fcc9229a0b133654614882a3a203a06b119e152f0b041b4244d7049e'
HEAD='735172a0af234c1379d8635ccd96041cb58d3e12'
T=datetime.datetime.fromisoformat
def compare(site,root,base,src,ev,deep):
    assert filehash(site/'registration.json')==REG
    m=read(site/'registration.json')
    info=m['checks']
    assert info['head']==HEAD and info['workflow_active'] is False
    assert info['profile']=='spanver-dual-backend-v1' and info['schema']=='spanver-runtime-provenance-v1'
    assert info['procedure_backend']=='spanver.module.verify' and info['requested_backend']=='spanver.product.verify:compact'
    assert len(info['named'])==6 and len(info['missing_from_tree'])==4
    assert m['plan']==filehash(site/'plan.md') and m['code']==filehash(src/'code'/m['script'])
    assert m['child']==filehash(src/'code/consumerchild63.py')
    assert m['generator']==filehash(src/'code/pairgen63.py')
    assert m['python']==read(ev/'audit/environmentF.json')['python310_exe']
    assert m['freeze']==filehash(ev/'frozen.json')
    assert m['contrasts']==filehash(ev/'contrasts/registration.json') and m['artificial']==filehash(ev/'contrasts/artificial.z')
    assert all(filehash(base/'source/compact/spanver'/f)==h for f,h in m['roles']['release'].items())
    assert 'compact63.dat' in m['roles']['release'] and 'compact63.dat' not in m['roles']['branch']
    for fname in ('module.py','ranker.py','evaluate.py','protocol_candidates.py','ranker_weights.json'):
        assert m['roles']['release'][fname]==m['roles']['branch'][fname]
    for path,h in read(ev/'audit/open.json')['approved'].items():
        if path in info['sources']:assert info['sources'][path]['sha256']==h
    assert info['sources']['docs/runtime_provenance.md']['git_blob']=='809ed6e162d5ef726eef4b6039ea9cd4b4a05b86'
    for path in ('module.py','product.py','evaluate.py','ranker.py','protocol_candidates.py'):
        assert m['roles']['branch'][path]==info['sources']['spanver/'+path]['sha256']
    start=read(root/'start.json');final=read(root/'complete.json')
    assert start['registration']==REG and start['code']==m['code']
    assert final['start']==filehash(root/'start.json') and final['artificial']==3072
    assert not any(final[t] for t in ('real_input_count','m7_calls','ranking','network','activated_workflows','protected_access'))
    assert T(m['utc'])<T(start['utc'])<=T(final['utc'])
    rows=gen.cases()
    assert m['sample']==gen.digest(rows)
    data=json.loads(zlib.decompress((ev/'contrasts/artificial.z').read_bytes()))
    saved=input_records(rows,ev/'contrasts',data)
    entries={};paths=[];reports={}
    for label in ('branch','release'):
        p=root/(label+'.json')
        assert filehash(p)==final['anchors'][label]
        batch=read(p)
        assert batch['label']==label and batch['start']==final['start']
        assert T(start['utc'])<=T(batch['utc'])<=T(final['utc'])
        record=batch['response']
        assert record['n']==len(record['coordinates'])==1536 and record['py']=='3.10.11'
        assert record['hashes']==digest(m['roles'][label])
        events=record['events']
        assert sum(events.get(s+'_call',0) for s in ('module','product'))==1536
        for s in ('module','product'):assert events.get(s+'_call',0)==events.get(s+'_return',0)
        assert set(record['opened'])<=set(m['roles'][label])
        name='evaluate_pairs.'+label
        entries[name]=[recount63.tos(a) for a in record['coordinates']]
        reports[name]=record
        paths.append(dict(tree=label,method=name,n=1536,source_sha256=m['roles'][label]['evaluate.py'],
                 module_calls=events.get('module_call',0),product_calls=events.get('product_call',0),
                 ranker_data_reads=record['opened'].get('ranker_weights.json',0),
                 compact63_reads=record['opened'].get('compact63.dat',0),
                 resources=' '.join(sorted(record['opened'])),coords_sha256=digest(entries[name]),source=label+'.json'))
    for arm in ('E2','base','rule53'):entries[arm]=[recount63.tos(q) for q in saved[arm]]
    metrics=[];diff=[]
    measure=protocol(base) if deep else None
    evidence=[recount63.evidence(x) for x in rows]
    for name,coords in entries.items():
        assert len(coords)==1536
        for r,spans in zip(rows,coords,strict=True):
            assert all(type(a)==type(b)==int and 0<=a<=b<len(r['model_output']) for a,b in spans)
        mat=recount63.total(fun(p) for fun,p in zip(evidence,coords,strict=True))
        assert check_totals(mat,len(rows))
        if name in reports:
            block=reports[name]
            for ix,lvl in enumerate(('span_level','token_level','pair_existence','fragment_candidate_level'),2):
                assert tuple(block['counters'][lvl][t] for t in ('tp','fp','fn','tn'))==recount63.read25(mat)[ix]
            assert block['outside']==mat[24]
        if measure:
            pred=[[dict(start=a,end=b,type='unsupported_addition') for a,b in obs] for obs in coords]
            recount63.verify_levels(measure(rows,pred),mat)
        metrics.extend(longrows(dict(method=name,n=len(rows),coords_sha256=digest(coords)),mat))
    for left,right in itertools.combinations(entries,2):
        a,b=entries[left],entries[right]
        diff.append(dict(left=left,right=right,n=len(a),coordinates=sum(p!=q for p,q in zip(a,b,strict=True)),
               any_span=sum(bool(p)!=bool(q) for p,q in zip(a,b,strict=True)),
               only_left=sum(bool(p) and not q for p,q in zip(a,b,strict=True)),
               only_right=sum(bool(q) and not p for p,q in zip(a,b,strict=True)),
               count_left=sum(map(len,a)),count_right=sum(map(len,b))))
    return {'entry-metrics.csv':metrics,'entry-comparison.csv':diff,'entry-paths.csv':paths}
def check(base,src,ev,deep=False):
    return compare(ev/'consumer',ev/'consumer',base,src,ev,deep)
def publish(mode):
    from collect63 import w,k,ev,copy,put
    site=w/'publication/consumer'
    root=w.parent/'entry63-01'
    tables=compare(site,root,k,w,ev,True)
    for p in tables['entry-paths.csv']:print(p['tree'],p['module_calls'],p['product_calls'],p['resources'])
    for p in tables['entry-comparison.csv']:
        if p['left']=='evaluate_pairs.branch':print(p['right'],p['coordinates'],p['any_span'])
    if mode=='install':
        for source,files in ((site,['plan.md','registration.json']),(root,['start.json','branch.json','release.json','complete.json'])):
            for n in files:copy(source/n,ev/'consumer'/n)
        assert tables==check(k,w,ev)
        for n,rows in tables.items():put(k/'tables'/n,csvbytes(rows))
        copy(Path(__file__),k/'tools'/Path(__file__).name)
        print('Installed',[(n,len(rows)) for n,rows in tables.items()],filehash(ev/'consumer/complete.json'))
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['audit'],['install'])
    publish(sys.argv[1])
