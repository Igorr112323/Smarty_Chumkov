"""Read-only audit of public aggregate evidence and exact identities. Standard library 3.10+."""
from pathlib import Path
import sys,json,hashlib,datetime,zlib,zipfile,os,itertools,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from exact63 import *
import gridtables63 as tab
GLOBAL='5103c65290d3c66981c2f9bdfc1a26f57c77a6b29fd4feca2656467e2a16fb2b'
CHOICE='8b26cdf4ce962fff5ebad4aa4c9a7a7e9a4c3631afa636ff8ad9f0530c71478f'
ORIGIN='d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec'
CAL='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
WEB='8d7047fcecc16031d78cb6dfb12e517ed0390e9c8ca1bd9dc75a685a037ca1a2'
PY=('3.10.11','3.12.14')
META=('start.json','training.json','lock.json','results.json','grid.g63')
def raw(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=False).encode()
def sha(data):return hashlib.sha256(data).hexdigest()
def digest(obj):return sha(raw(obj))
def sat(stamps):
    dates=[datetime.datetime.fromisoformat(x) for x in stamps]
    assert all(d.tzinfo for d in dates) and dates==sorted(dates),stamps
def listed(root,rel):
    assert not rel.startswith(('/','.')) and not any(c in rel for c in (':','\\','\0'))
    path=root/rel
    assert root.resolve() in path.resolve().parents and not path.is_symlink()
    return path
def ensure(path,h):
    assert filehash(path)==h,path
    return read(path)
def phase(s):return 'facts' if s.startswith('P') else s
def suffix(s):
    if s=='N':return '-later'
    if s=='S':return '-deep'
    if s in tuple('OQRTUVWXYZ')+('AA','AC','AD','AE','AF','AG','AH','AI'):return '-final'
    return ''
def cross(root,s,base,address,book,code):
    entry=read(base/'status.json')
    assert entry['stage']==s and not entry['mismatches'] and set(entry['versions'])==set(PY)
    assert all(entry['identical_between_versions'].values())
    answers={};n=0;calls=0
    for key,v in entry['versions'].items():
        proof=ensure(base/(key+'.json'),v)
        assert proof['version']==key and proof['stage']==s and not proof['verified']['coordinate_errors']
        assert proof['open_results']==filehash(root/s/'results.json') and proof['packages']==filehash(address)
        assert proof['worker']==filehash(code/'projector63.py') and proof['code']==filehash(code/'cross63.py')
        verified=proof['verified']['checked']
        assert len(verified)==len(book)
        for k,q in book.items():
            item=verified[k]
            assert item['coordinates']==q['coords'] and item['pairs']==551
            assert item['counters']==digest(q) and not item['mismatches'] and item['measures_equal']
        assert proof['verified']['rows']==551*len(verified)
        n+=proof['verified']['rows']
        answers[key]=[{k:d[k] for k in ('full','calls','model_hashes','spans','tokens')} for d in proof['export_runs']]
        calls+=sum(d['calls'] for d in answers[key])
    assert answers[PY[0]]==answers[PY[1]] and n==entry['compared']
    return answers,n,calls
def audit_stage(root,code,plans,s):
    d=root/s;proof=root/'certificates';suffix_=suffix(s)
    start,train,lock,t=(read(d/n) for n in META[:4])
    a=read(proof/'counts'/(s+'.json'))
    gr=read(proof/'grids'/(s+'.json'))
    for n in META+ (('axis.json',) if s=='AG' else ()):
        assert filehash(d/n)==a['checksums'][n]
    assert gr['decision']==filehash(d/'lock.json')==t['lock']
    assert filehash(d/'grid.g63')==gr['grid']
    assert gr['script']==filehash(code/'auditgrid63.py') and gr['order']==filehash(code/'order63.py')
    assert a['stage']==s==gr['stage'] and a['plan']==phase(s)
    assert a['independent']==filehash(code/'recount63.py') and a['code']==filehash(code/'review63.py')
    reg=ensure(plans/phase(s)/'registration.json',a['receipt'])
    assert reg['plan_sha256']==filehash(plans/phase(s)/'plan.md')==start['plan']
    assert a['when']==[reg['utc']]+[q['utc'] for q in (start,train,lock,t)]
    sat(a['when'])
    if s.startswith('P'):
        parent='A' if s=='PH' else s[1:]
        src=ensure(root/'facts/start.json',start['source'])
        assert filehash(root/parent/'lock.json')==start['parent'] and train['parent']==filehash(root/parent/'training.json')
        assert train['operator']==filehash(code/'facts63.py')
        files=src['source']
    else:
        src=start;files=start['files']
        assert set(train['training'])=={z+str(k) for z in SCHEMES for k in range(5)}
    assert src['global_sha']==GLOBAL and src['selection']==CHOICE
    assert all(filehash(listed(code,k))==v for k,v in files.items())
    if s=='AG':
        axis=read(d/'axis.json')
        assert axis['code']==filehash(code/'fitAGrepair63.py') and axis['plan']==filehash(plans/'axis/plan.md')
        sat([read(plans/'axis/registration.json')['utc'],axis['utc'],lock['utc']])
    assert lock['size']==gr['options']==start['combinations'] and lock['menu']==start['menu']
    assert lock['start']==filehash(d/'start.json') and lock['training']==filehash(d/'training.json')
    summary=gr['summary']
    assert summary['selected']==lock['chosen'] and summary['nested']==lock['nested']
    co=[lock['chosen'][k] for k in ['S','W','M','filtered']]+start['diagnostics']
    assert list(dict.fromkeys(i for i in co if i is not None))==lock['frozen']
    book={scope+'.'+k:v for scope,z in t['metrics'].items() for k,v in z.items()}
    assert {k:dict(rows=551,sha=digest(q)) for k,q in book.items()}==a['checks']
    assert len(book)*551==a['independently_verified']
    addr=root/('ship'+suffix_)/s/'index.json'
    idx=read(addr)
    assert idx['stage']==s and idx['identical'] and idx['source']==filehash(code/'ship63.py')
    assert [it['index'] for it in idx['items']]==lock['frozen']
    base=root/('cross'+suffix_)/s
    responses,n,calls=cross(root,s,base,addr,book,code)
    assert n==2*a['independently_verified']
    for it in idx['items']:
        name=it['name']
        assert it['stage']==s and name==s+'-'+str(it['index'])
        assert it['version']=='0.4.0' and it['web']==WEB and it['share_calibration']==CAL and it['baseline']==ORIGIN
        assert it['selection']==t['lock'] and it['zip_ok']==(it['bytes']<=600000)
        assert it['recipe']==lock['definitions'][str(it['index'])]
        receipt=read(root/'preflight'/s/(name+'.json'))
        assert receipt['sha256']==it['sha256'] and all(receipt['equal'].values())
        assert [q['version'] for q in receipt['measurements']]==list(PY)
        assert all(q['inputs']==12 and max(q['errors'])<1.e-9 for q in receipt['measurements'])
    return idx['items'],book,responses,n,calls
def corrected(root,s,code,plans,data):
    older,book,values,n,calls=data
    u=root/'unicode'
    area=u/'cross'/s;addr=u/'releases'/s/'index.json'
    proof=read(u/'proofs'/(s+'.json'))
    rec=ensure(addr,proof['index'])
    assert proof['status']==filehash(area/'status.json') and proof['all_old_hashes_equal']
    assert proof['program']==rec['code']==filehash(code/'compat63.py')
    assert rec['identical'] and rec['original']==filehash(root/('ship'+suffix(s))/s/'index.json')
    assert rec['plan']==filehash(plans/'unicode/plan.md')
    repeated,rr,cc=cross(root,s,area,addr,book,code)
    assert rr==n==proof['compared'] and cc==calls==proof['calls'] and repeated==values
    for version,z in proof['versions'].items():
        assert z['after']==filehash(area/(version+'.json'))
        assert z['before']==filehash(root/('cross'+suffix(s))/s/(version+'.json'))
    for old,new in zip(older,rec['items'],strict=True):
        name=new['name']
        for k in ('stage','index','name','config','raw_weights','theta','recipe','selection','model_sha256','web','share_calibration','zip_ok'):
            assert old[k]==new[k],(s,name,k)
        assert new['erratum']['original']==old['sha256']
        assert new['zip_ok'] and new['bytes']<=600000
        t=ensure(u/'technical'/s/(name+'.json'),proof['technical'][name])
        previous=ensure(root/'preflight'/s/(name+'.json'),t['old'])
        assert t['measurements']==previous['measurements'] and t['all_same'] and t['archive']==new['sha256']
        assert len(t['extra'])==2 and all(z['status']=='accepted' for z in t['extra'])
    return rec['items']
def registered(root,code,plans):
    path=root/'slate.json'
    slate=read(path)
    assert slate['global_plan']==GLOBAL==filehash(plans/'plan.md')
    assert slate['selection']==CHOICE==filehash(plans/'selection/plan.md')
    for k,h in slate['procedures'].items():assert filehash(listed(code,k+'.py'))==h
    for label,h in slate['registrations'].items():
        reg=ensure(listed(plans,label+'/registration.json'),h)
        assert reg['global_sha256']==GLOBAL and reg['plan_sha256']==filehash(plans/label/'plan.md')
        sat([reg['utc'],slate['utc']])
    for label,h in slate['verification'].items():assert filehash(listed(root/'certificates',label))==h
    order=slate['plan_stage_order']
    assert len(order)==len(set(order))==39
    assert sat([read(plans/phase(k)/'registration.json')['utc'] for k in order]) is None
    assert slate['roster']==digest(slate['candidates']) and slate['archive']==ORIGIN
    assert len(slate['errata'])==19
    items=[];sums=collections.Counter()
    for s in order:
        proof=ensure(root/'certificates/packages'/(s+'.json'),slate['receipts'][s])
        sat([proof['utc'],slate['utc']])
        assert proof['independent']==filehash(root/'certificates/counts'/(s+'.json'))
        assert proof['grid']==filehash(root/'certificates/grids'/(s+'.json'))
        assert proof['cross']==filehash(root/('cross'+suffix(s))/s/'status.json')
        assert proof['export']==filehash(root/('ship'+suffix(s))/s/'index.json')
        result=audit_stage(root,code,plans,s)
        ix,book,v,r,c=result
        assert r==proof['rows'] and c==proof['actual_calls'] and not proof['differences']
        if s in slate['errata']:
            ix=corrected(root,s,code,plans,result)
            assert filehash(root/'unicode/proofs'/(s+'.json'))==slate['errata'][s]['pin']
            sums.update(dict(unicode_packages=len(ix),unicode_tech_extra=len(ix)*2,unicode_tech_repeat=len(ix)*24,repeated_calls=c,repeated_comparisons=r))
        for it in ix:
            t=proof['checks'][it['name']]
            assert t['tokens5'] and t['tests']==24 and t['technical']==filehash(root/'preflight'/s/(it['name']+'.json'))
            sums.update(dict(tests=24,tokens=t['tokens'],under_limit=int(it['zip_ok'])))
        grid=read(root/s/'lock.json')
        sums.update(dict(packages=len(ix),rows=r,actual_calls=c,differences=0,options=grid['size']))
        assert read(root/s/'training.json')['schemes']==slate['schemes']
        items.extend(ix)
    assert items==slate['candidates'] and len(items)==253 and sums['options']==555153
    assert dict(sums)==slate['totals'],(dict(sums),slate['totals'])
    return slate
def levels(total,metrics,pairs):
    check_totals(total,pairs)
    assert metrics['n_pairs']==pairs and metrics['protocol_version']=='1.0.0'
    keys=('span_coverage','span_coverage_1to1','span_strict','token_level','pair_existence','fragment_candidate_level')
    for key,v in zip(keys,four(total).values(),strict=True):
        entry=metrics[key]
        assert [entry.get(q) for q in ('tp','fp','fn','tn')]==v
        for name,p in counts(v).items():
            u=ratio(p)
            if u is None:assert entry[name] is None
            else:assert abs(entry[name]-float(u))<1.e-13
    assert metrics['fragment_candidate_level']['out_of_universe_predictions']==total[-1]
    assert 0<=metrics['type_correct']<=total[8]
def complete(root,code,plans,slate):
    f=read(root/'frozen.json')
    assert f['scope']=='open-only' and f['authorization_for_final_test'] is False
    assert f['code']==filehash(code/'freeze63.py') and f['procedure']==CHOICE
    rank=ensure(root/'rankings.json',f['ranks'])
    rep=ensure(root/'validation/complete.json',f['complete'])
    begin=ensure(root/'validation/start.json',rep['start'])
    assert rank['selection']==CHOICE and rank['reports']==f['complete']
    assert filehash(root/'slate.json')==f['slate']==rep['slate']==rank['slate']==begin['slate']
    assert rep['roster']==slate['roster'] and rep['n']==begin['packages']==len(rep['receipts'])==253
    assert rep['calls']==253*150 and begin['count']==150
    assert f['labels']==rank['winners'] and f['primary']==rank['winners']['package']
    assert rank['items'][f['primary']]==f['open']
    sat([slate['utc'],begin['utc'],rep['utc'],rank['utc'],f['utc']])
    allmix=set()
    for it in slate['candidates']:
        name=it['name']
        if name==f['primary']:assert it==f['item']
        loc=root/'validation/receipts'/name
        post=ensure(loc/'verified.json',rep['receipts'][name])
        pin=ensure(loc/'start.json',post['start'])
        sat([begin['utc'],pin['utc'],post['utc'],rep['utc']])
        for label in ('item','slate','name','driver','worker','global_start'):assert post[label]==pin[label]
        assert post['item']==digest(it) and post['slate']==f['slate'] and post['global_start']==rep['start']
        assert post['worker']==filehash(code/'valworker63.py') and post['driver']==filehash(code/'validation63.py')
        assert post['rows']==150 and post['one_call_per_request'] and max(post['features_max'])<1.e-9
        levels(post['total'],post['metrics'],150)
        allmix.add(post['measurements']['mixture'])
    assert len(allmix)==1
    return f,rank,rep
def rebuild(root,code,plans):
    slate=registered(root,code,plans)
    f,rank,rep=complete(root,code,plans,slate)
    stats,choices=tab.procedure(root,slate['plan_stage_order'],rep,True)
    assert len(choices)==253 and len(stats)==(253+39+4+1)*24+3+253
    rows=tab.models(stats,choices,slate,rank)
    assert rank['open_pass_count']==sum(q['pass_D'] for q in rows)
    return stats,tab.files(stats,rows,f['primary']),f,rank
def package(p,expected,it,original=True):
    with zipfile.ZipFile(p) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
        parts={k:z.read(k) for k in z.namelist()}
    assert p.stat().st_size==expected['bytes'] and len(parts)==expected['files']
    assert filehash(p)==expected['sha256']
    m={n:v for v,n in (line.split('  ',1) for line in parts['SHA256SUMS.txt'].decode('ascii').splitlines())}
    assert m=={k:sha(v) for k,v in parts.items() if k!='SHA256SUMS.txt'}
    assert m['spanver/web.py']==it['web']==WEB and m['spanver/share_calibration.json']==it['share_calibration']==CAL
    if original:
        assert m['spanver/entry63.py']==it['shared_inference'] and sha(parts['SHA256SUMS.txt'])==it['manifest']
        assert it['executable_code']==digest({k:h for k,h in m.items() if k.endswith(('.py','.pyc'))})
        assert it['internal_bytes']==sum(map(len,parts.values()))
    d=parts['spanver/compact63.dat']
    assert sha(d)==it['model_sha256'] and len(d)==it['model_bytes']
    obj=json.loads(zlib.decompress(d))
    assert obj['schema']==it['compact_schema']=='compact63.1'
    assert obj['name']==it['name'] and obj['stage']==it['stage'] and obj['recipe']==it['recipe']
    if obj['stage'] in ('E','PE'):
        for name in ('W','S'):
            for head in obj['weights'].get(name,[]):
                head[-1]={int(k):v for k,v in head[-1].items()}
    assert digest(obj)==it['numerical_config'] and digest(obj['weights'])==it['raw_weights']
    assert digest(obj['weights']['theta'])==it['theta']
    assert digest({k:v for k,v in obj.items() if k!='weights'})==it['config']
    return m
def check_local_archives(w,code,plans):
    count=corrected_count=0
    for d in sorted(p.parent.name for p in w.glob('*/grid.g63')):
        original=w/('ship'+suffix(d))/d
        for it in read(original/'index.json')['items']:
            package(original/(it['name']+'.zip'),it,it);count+=1
        work=w/'unicode/releases'/d
        if (work/'index.json').is_file():
            for it in read(work/'index.json')['items']:
                package(work/(it['name']+'.zip'),it,it);corrected_count+=1
    print('Verified local ZIPs',count,corrected_count,flush=True)
    assert count==253 and corrected_count==139
if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O')
    w=Path(os.environ['WORK63'])
    if sys.argv[1:]==['archives']:check_local_archives(w,w/'code',w/'plans')
    elif sys.argv[1:]==['open']:
        stats,tables,f,rank=rebuild(w,w/'code',w/'plans')
        print('Verified open receipts',len(stats),{k:len(v) for k,v in tables.items()},f['primary'])
    else:raise SystemExit('Use verify63.py in the public kit')

