"""Recount true Chromium interaction with 18 TXT/MD scenarios and 5 separate constrained sessions."""
import sys,hashlib,datetime,json,zlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import digest,read,filehash,csvbytes
T=datetime.datetime.fromisoformat
BASE_REG='cfc8877347d2dbbc1272b44aeaebbc1b3bfcce13e78ffc26c8f84c9711dc5b25'
BASE_END='45252f80b55873e490a1c1948ece1205658c3951306e97a2e6bb3de11d8385c1'
LIMIT_REG='101151c9d96e92a81a922eb9319154955f6bbb66618370cceca076b43231b63e'
LIMIT_END='d8d1b9855889aa3757ce6205773933ba6a161480b1f3368865bce40084bbc854'
def sha(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def fields(r,a,d):
    m=r['meta']
    assert len(a)==m['answer_len'] and len(d)==m['doc_len'] and m['tokens']==len(a.split())
    assert m['method']=='Q-18651' and m['backend']=='compact' and m['offsets']=='unicode-zero-based-inclusive'
    assert m['n_spans']==len(r['spans']) and m['ai_authorship_verified'] is False
    assert math.isfinite(m['elapsed_ms']) and m['elapsed_ms']>=0
    assert 0<=r['answer_risk']<=1 and 0<=r['ai_share']<=1 and 0<=m['reliability']<=1
    assert len(m['token_feature_means'])==5 and all(map(math.isfinite,m['token_feature_means']))
    previous=-1
    for row in r['spans']:
        lo=row['start'];hi=row['end']
        assert type(lo) is type(hi) is int and previous<lo<=hi<len(a)
        assert len(a[lo:hi+1])==hi-lo+1 and 0<=row['risk']<=1 and 0<=row['confidence']<=1
        assert row['type'] in ('entity','number','contradiction','omission','temporal','scope','unsupported_addition')
        previous=hi
    clean=dict(r,meta={key:t for key,t in m.items() if key!='elapsed_ms'})
    return digest(clean)
def files(base,src,site,raw,ref):
    sys.path.insert(1,str(src/'code'))
    import filecases63 as cases
    sys.path.pop(1)
    assert filehash(site/'registration.json')==BASE_REG and filehash(raw/'complete.json')==BASE_END
    m=read(site/'registration.json')
    assert m['plan']==filehash(site/'plan.md') and m['code']==filehash(src/'code'/m['script'])
    assert m['js']==filehash(src/'code/filepage63.cjs') and m['helper']==filehash(src/'code/filecases63.py')
    assert m['browser']==filehash(ref/'browser.json') and m['page']==read(ref/'registration.json')['page']
    assert not m['ranking'] and not m['real_inputs'] and not m['timing']
    assert m['data']==cases.descriptors()
    start=read(raw/'start.json');end=read(raw/'complete.json')
    assert m['runtime']==filehash(base/'runtime/spanver-0.4.0.exe')==start['product']==end['product']
    assert start['registration']==end['registration']==BASE_REG
    assert T(m['utc'])<T(start['utc'])<T(end['utc'])
    assert end['start']==filehash(raw/'start.json') and end['files']==filehash(raw/'files.z')
    track=json.loads(zlib.decompress((raw/'files.z').read_bytes()))
    assert len(track)==13 and sha(track['summary.json'])==end['summary']
    report=json.loads(track['summary.json'])
    assert report['summary']=={'external':0,'posts':6,'crashes':0}
    assert len(report['valid'])==6 and len(report['negative'])==12
    results=[];neg=[]
    for (name,a,d,ba,bd),q,h in zip(cases.trials(),report['valid'],m['data']['valid'],strict=True):
        assert q['label']==name==h['label']
        for key in ('answer','document'):
            f=q['files'][key]
            assert f['hash']==h[key]['input'] and f['counter']==f['length']==h[key]['length'] and not f['error']
        a=cases.normalize(a);d=cases.normalize(d)
        assert q['status']==200 and q['posts']==1 and q['errors']==0 and q['filename']=='spanver.json'
        assert all(q[item] for item in ('input','whole','match','heading','reset','complete','report'))
        rx=track[name+'-api.json'];saved=track[name+'-save.json']
        assert q['api']==sha(rx) and q['export']==sha(saved)
        obj=json.loads(rx)
        assert obj==json.loads(saved)
        vector=fields(obj,a,d)
        n=len(obj['spans'])
        assert n==q['n']==q['exported'] and q['rows']==q['marks']==min(200,n)
        assert q['notice']==(n>200)
        assert q['rowClick'] is q['keyClick'] is (True if n else None)
        results.append(dict(case=name,document_points=len(d),answer_points=len(a),doc_bytes=h['document']['bytes'],
             answer_bytes=h['answer']['bytes'],http=q['status'],doc_counter=q['files']['document']['counter'],
             answer_counter=q['files']['answer']['counter'],n=n,rows=q['rows'],marks=q['marks'],notice=q['notice'],
             json_spans=q['exported'],same_json=q['complete'],all_text=q['whole'],coordinates=q['match'],
             click=q['rowClick'],key=q['keyClick'],reset=q['reset'],fields_sha256=vector,
             api_sha256=q['api'],export_sha256=q['export']))
    for q in report['negative']:
        assert q['unchanged'] and q['hidden'] and q['posts']==0 and q['reason']
        if q['mode']=='file':assert q['bytes']==m['data']['invalid'][q['name']]['bytes']
        neg.append(q)
    assert {(x['field'],x['name']) for x in neg}=={(f,t) for f in ('answer','document') for t in [*m['data']['invalid'],'empty','space']}
    return {'files-positive.csv':results,'files-negative.csv':neg},report
def memory(src,site,raw,first,ref,report):
    sys.path.insert(1,str(src/'code'))
    import limitcases63 as samples
    sys.path.pop(1)
    m=read(site/'registration.json')
    assert filehash(site/'registration.json')==LIMIT_REG and filehash(raw/'complete.json')==LIMIT_END
    assert m['files'][m['script']]==filehash(src/'code/limitrun63.py')
    assert all(filehash(src/'code'/n)==h for n,h in m['files'].items())
    assert m['plan']==filehash(site/'plan.md')
    assert m['original']==BASE_REG and m['previous']==BASE_END and m['observation']==filehash(first/'observed.json')
    assert read(first/'observed.json')['PeakWorkingSet64']==11295313920
    assert m['engine']==read(ref/'browser.json')['browser'] and m['page']==read(ref/'registration.json')['page']
    assert m['process_cap']==4*1024**3 and m['job_cap']==5*1024**3
    assert m['cases']==[samples.descriptor(v) for v in samples.CASES]
    assert m['cases'][-1]['digest']==read(first/'registration.json')['data']['valid'][5]['answer']['input']
    start=read(raw/'start.json');end=read(raw/'complete.json')
    assert start['registration']==end['registration']==LIMIT_REG and start['binary']==m['binary']==read(first/'registration.json')['runtime']
    assert end['start']==filehash(raw/'start.json')
    assert set(end['results'])==set(samples.CASES)
    prior=T(start['utc'])
    assert T(m['utc'])<prior<T(end['utc'])
    table=[];stages=[]
    for case in m['cases']:
        name=case['name']
        p=raw/name
        a=read(p/'start.json');r=read(p/'finish.json')
        assert name==r['case']==a['case'] and a['receipt']==end['start']
        assert end['results'][name]==filehash(p/'finish.json') and r['start']==filehash(p/'start.json')
        assert prior<=T(a['utc'])<=T(r['utc'])<=T(end['utc'])
        prior=T(r['utc'])
        assert r['status'] in ['completed','error','host_limit']
        assert r['job_cap']==m['job_cap'] and r['peak']['process_cap']==m['process_cap']
        prev=0;grp=0;events={}
        lines=[json.loads(b) for b in (p/'steps.txt').read_bytes().splitlines()]
        assert [v['step'] for v in r['log']]==lines
        for j,line in enumerate(r['log']):
            e=line['step'];peak=line['observed']
            stage=e['stage'];events[stage]=e
            assert peak['process_cap']==m['process_cap']
            assert prev<=peak['peak_committed_process']<=r['peak']['peak_committed_process']
            assert grp<=peak['peak_committed_job']<=r['peak']['peak_committed_job']
            prev,grp=peak['peak_committed_process'],peak['peak_committed_job']
            assert e['external']==0 and e['requests'] in (0,1)
            if stage=='loaded':assert e['version']==report['browser'] and e['pw']==report['pw']
            if stage in ('answer-ready','doc-ready'):
                assert case['digest']==e['hash'] and case['length']==e['counter'] and case['utf16']==e['utf16']
            if stage=='sent':assert e['same']
            if stage=='report':assert e['hash']==case['digest']
            if stage=='download':assert e['api']==r['api']['sha'] and e['export']==r['save']['sha']
            stages.append(dict(case=name,step=j+1,event=stage,requests=e['requests'],page_errors=e['errors'],
                   tab_crashes=e['crashes'],external=e['external'],status=e.get('status',''),reason=e.get('reason',''),
                   peak_process=prev,peak_group=grp,observed_hash=e.get('hash','')))
        for obj,path in [('api','api.json'),('save','save.json')]:
            if obj in r:
                assert r[obj]['sha']==filehash(p/path) and r[obj]['data']==read(p/path)
                assert r[obj]['fields']==fields(r[obj]['data'],samples.text(name),samples.text(name))
        assert r['same']==('api' in r and 'save' in r and r['api']['data']==r['save']['data'])
        if r['status']=='completed':
            assert r['exit']==0 and r['same'] and 'complete' in events and 'cleared' in events
            assert events['reply']['status']==200 and events['complete']['requests']==1
        table.append(dict(case=name,length=case['length'],newlines=case['newlines'],utf16=case['utf16'],
            status=r['status'],exit=r['exit'],seen=lines[-1]['stage'],requests=lines[-1]['requests'],
            HTTP=events.get('reply',{}).get('status',''),api_saved='api' in r,post_data_equal=events.get('sent',{}).get('same',''),
            full_text_observed='report' in events,both_files_equal=r['same'],clear_confirmed='cleared' in events,
            page_errors=lines[-1]['errors'],tab_crashes=lines[-1]['crashes'],external=lines[-1]['external'],
            technical_stop=events.get('failed',{}).get('reason',''),peak_process=r['peak']['peak_committed_process'],
            peak_group=r['peak']['peak_committed_job'],process_cap=m['process_cap'],group_cap=m['job_cap'],input_sha256=case['digest']))
    return {'files-constrained.csv':table,'files-stages.csv':stages}
def audit(base,src,site,raw,other,limited,ref):
    data,report=files(base,src,site,raw,ref)
    data.update(memory(src,other,limited,site,ref,report))
    return data
def prove(base,ev,src):
    p=ev/'files';q=ev/'memory'
    return audit(base,src,p,p,q,q,ev/'formats')
def publish(cmd):
    from collect63 import w,k,ev,put,copy
    f=w/'publication/files';root=w.parent/'files63-01'
    m=w/'publication/memory';observ=w.parent/'memory63-01'
    ref=w/'publication/interfaces'
    rows=audit(k,w,f,root,m,observ,ref)
    print('Cases',[(v['case'],v['n'],v['rows'],v['json_spans']) for v in rows['files-positive.csv']])
    print('Constrained',[(v['case'],v['HTTP'],v['status'],v['seen'],v['peak_process']) for v in rows['files-constrained.csv']])
    print('Tables',[(k,len(v)) for k,v in rows.items()])
    if cmd=='install':
        for src,dest,names in [(f,'files',['plan.md','registration.json','observed.json']),
              (root,'files',['start.json','files.z','complete.json']),
              (m,'memory',['plan.md','registration.json']),(observ,'memory',['start.json','complete.json'])]:
            for n in names:copy(src/n,ev/dest/n)
        for case in read(m/'registration.json')['cases']:
            for item in ['start.json','finish.json','steps.txt','api.json','save.json']:
                p=observ/case['name']/item
                if p.is_file():copy(p,ev/'memory'/case['name']/item)
        assert rows==prove(k,ev,w)
        for n,v in rows.items():put(k/'tables'/n,csvbytes(v))
        copy(Path(__file__),k/'tools'/Path(__file__).name)
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['audit'],['install'])
    publish(sys.argv[1])
