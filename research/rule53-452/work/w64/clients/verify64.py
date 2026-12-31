"""Second pass over saved synthetic evidence. No subprocesses, no product imports or endpoints."""
from pathlib import Path
import csv,io,sys,json,os,traceback,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from static64 import *
import specimens64
VERSION_ORDER=('3.10.11','3.12.14','3.11.9','3.13.17','3.14.11','3.15.3')
FORMS=('zip310','zip312','exe')
def compare(record,descriptor,release):
    m=record['meta'];regions=record['spans']
    assert m['backend']=='compact' and m['method']==release and not m['ai_authorship_verified']
    assert m['n_spans']==len(regions) and m['tokens']==descriptor['answer']['tokens']
    assert m['answer_len']==descriptor['answer']['len'] and m['doc_len']==descriptor['document']['len']
    assert m['offsets']=='unicode-zero-based-inclusive' and len(m['token_features'])==len(m['token_feature_means'])==5
    assert all(math.isfinite(t) for t in m['token_feature_means'])
    assert 0<=m['mean_token_risk']<=1 and 0<=record['ai_share']<=1 and 0<=record['answer_risk']<=1
    assert m['reliability']==round(1-record['answer_risk'],6) and record['answer_risk']==round(max([s['risk'] for s in regions] or [0]),4)
    assert all(0<=s['risk']<=1 and 0<=s['confidence']<=1 and s['type'] and 0<=s['start']<=s['end']<m['answer_len'] for s in regions)
    assert all(a['end']<b['start'] for a,b in zip(regions,regions[1:]))
    long=m['answer_len']>4096 or m['doc_len']>65536
    assert long==descriptor['long'] and long==m['path'].startswith('E2-')
    assert m['detector']==('Q-18651' if long else release)
    assert math.isfinite(m['elapsed_ms']) and m['elapsed_ms']>=0
    same={**record,'meta':{k:v for k,v in m.items() if k!='elapsed_ms'}}
    return HASH(js(same))
def expected_counts():
    return dict(direct=96,tokens=96,cli_file=48,cli_text=21,cli_reject=36,cli_misc=9,http_post=48,
        http_bom=3,http_parallel=36,http_reject=57,http_page=6,owned_servers=3,browser=51,
        browser_reject=36,browser_sessions=6,update=4,receipts=25,artifact_bytes=2,files_in_place=2)
def replay(area):
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
    assert checked(area).parent==HERE and (area.name=='confirmation' or re.fullmatch('rehearsal[0-9]{2}',area.name))
    head=read(area/'start.json')
    assert head['protocol_version']==PROTOCOL and head['synthetic_only']
    identity=head['identity'];name=identity['model']
    spec=read(area/'inputs/spec.json')
    assert spec==specimens64.descriptors() and digest(spec)==head['input_digest']
    index={q['id']:q for q in spec['valid']}
    for p in list(spec['invalid'])+[r[k] for r in spec['valid'] for k in ('answer','document')]:
        path=checked(area/'inputs'/p['path'])
        assert sha(path)==p['sha'] and path.stat().st_size==p['bytes']
    expected=expected_counts()
    logs=[];stats={};observations={};overflow=[];truncated=[];failures=[];max_mem=[];streams={}
    def attempt(scope,arm,label,fn):
        try:
            assert fn()
            code=True
            why=''
        except Exception as error:
            code=False
            frame=traceback.extract_tb(error.__traceback__)[-1]
            why=type(error).__name__+' line '+str(frame.lineno)
            failures.append([scope,arm,label,why])
        logs.append(dict(section=scope,arm=arm,item=label,passed=int(code),error=why))
        counts=stats.setdefault(scope,[0,0])
        counts[0]+=int(code);counts[1]+=1
    def direct(entry):
        trial=read(root/(entry+'.json'))
        ref=read(root/'complete.json')['rows'][entry]
        assert sha(root/(entry+'.json'))==ref['source']
        s=compare(trial['output'],index[entry],name)
        if version==VERSION_ORDER[0]:observations[entry]=s
        return trial['python']==version and s==observations[entry]==ref['stable'] and trial['version']==identity['version']
    def tokens(entry):
        record=read(root/(entry+'.json'))
        m=record['output']['meta']
        trace=record['tokens']
        if version==VERSION_ORDER[0]:streams[entry]=trace['stream']
        assert trace['mean']==m['token_feature_means'] and trace['risk']==m['mean_token_risk']
        assert re.fullmatch('[a-f0-9]{64}',trace['stream'])
        return trace['tokens']==m['tokens']==index[entry]['answer']['tokens'] and trace['features']==5*trace['tokens']
    token_totals={};token_differences=[]
    for version in VERSION_ORDER:
        root=area/('direct-'+version.replace('.',''))
        accepted=0
        for key in index:
            attempt('direct',version,key,lambda:direct(key))
            attempt('tokens',version,key,lambda:tokens(key))
            if logs[-1]['passed']:
                accepted+=index[key]['answer']['tokens']
                if read(root/(key+'.json'))['tokens']['stream']!=streams.get(key):token_differences.append([version,key])
        token_totals[version]=accepted
    def cli(key,wanted,label=None):
        receipt=read(root/(key+'.json'))
        raw=(root/(key+'.out')).read_bytes()
        assert HASH(raw)==receipt['out'] and sha(root/(key+'.err'))==receipt['err']
        assert receipt['exit']==wanted and receipt['ok'] and not receipt['timeout']
        if label:return compare(json.loads(raw),index[label],name)==observations[label]==receipt['stable']
        if key=='version':return raw.decode('utf8').strip()=='spanver '+identity['version']
        item=json.loads(raw)
        if key=='lexical':return bool('spans' in item and 0<=item['answer_risk']<=1)
        return wanted==2 and isinstance(item.get('error'),str) and bool(item['error'])
    def http(key,wanted,label=None):
        receipt=read(root/(key+'.json'))
        raw=(root/(key+'.body')).read_bytes()
        assert len(raw)==receipt['bytes'] and HASH(raw)==receipt['body']
        assert receipt['code']==wanted and receipt['ok']
        hdr={k.lower():v for k,v in receipt['headers'].items()}
        assert hdr['cache-control']=='no-store' and hdr['x-content-type-options']=='nosniff' and int(hdr['content-length'])==len(raw)
        assert hdr['referrer-policy']=='no-referrer' and "connect-src 'self'" in hdr['content-security-policy']
        if label:return compare(json.loads(raw),index[label],name)==observations[label]==receipt['stable']
        if key=='health':return json.loads(raw)=={'status':'ok','service':'spanver','backend':'compact'}
        if key=='page':return HASH(raw)==identity['ui']['page']
        return wanted>=400 and bool(json.loads(raw).get('error'))
    def server():
        m=read(root/'server.json')
        return m['owned'] and m['alive'] and m['port_after'] and m['banner']=='Spanver  http://localhost:8765/  (compact)'
    def websession():
        response=read(root/'result.json')
        worker=read(root/'browser.json')
        assert response['ok'] and not response['failures'] and not response['pageErrors']
        assert worker['exit']==0 and worker['process_cap']==4*1024**3 and worker['group_cap']==5*1024**3
        assert worker['peak_process']<=worker['process_cap'] and worker['peak_group']<=worker['group_cap']
        assert response['counters']['blocked']==response['counters']['crashes']==0
        assert response['counters']['posts']==len(response['submitted'])==len(keys)
        max_mem.append(dict(arm=mode,trial=kind,process=worker['peak_process'],group=worker['peak_group']))
        return True
    def web(key):
        label=key.split('-')[0];selected=index[label]['ui_reference']
        r=read(root/(key+'-state.json'))
        assert r in read(root/'result.json')['submitted']
        value=read(root/(key+'-reply.json'))
        saved=read(root/(key+'-save.json'))
        assert saved==value and sha(root/(key+'-reply.json'))==r['raw_sha'] and sha(root/(key+'-save.json'))==r['export_sha']
        assert compare(value,index[selected],name)==observations[selected]
        n=len(saved['spans'])
        assert r['visible']==min(200,n) and r['total']==r['exported']==n and r['notice']==(n>200)
        assert r['request']==200 and r['unicode'] and r['full'] and r['reset'] and r['keyboard']==(n>0)
        if r['screen']:assert sha(root/(key+'.png'))==r['screen']
        over=max(stage['width']-stage['viewport'] for stage in (r['view'],r['entry']))
        if over>0:overflow.append([mode,key,over])
        if n>200:truncated.append([mode,key,n,r['visible']])
        return True
    def negative(item,field):
        rows=[r for r in read(root/'result.json')['invalid'] if r['field']==field and r['id']==item]
        return len(rows)==1 and rows[0]['hidden'] and rows[0]['retained'] and rows[0]['posts']==0 and bool(rows[0]['error'])
    for mode in FORMS:
        root=area/('cli-'+mode)
        for key,desc in index.items():
            attempt('cli_file',mode,key,lambda:cli('file-'+key,0,key))
            if desc['may_cli_text']:attempt('cli_text',mode,key,lambda:cli('text-'+key,0,key))
        for fld in ('answer','document'):
            for r in spec['invalid']:
                code='reject-'+fld+'-'+r['id']
                attempt('cli_reject',mode,code,lambda:cli(code,2))
        for k,rc in [('version',0),('lexical',0),('missing-weights',2)]:
            attempt('cli_misc',mode,k,lambda:cli(k,rc))
        root=area/('http-'+mode)
        attempt('owned_servers',mode,'loopback',server)
        for key in ('health','page'):attempt('http_page',mode,key,lambda:http(key,200))
        for key in index:attempt('http_post',mode,key,lambda:http('post-'+key,200,key))
        attempt('http_bom',mode,'unicode',lambda:http('bom',200,'unicode'))
        for i in range(12):
            key='parallel-'+str(i)
            attempt('http_parallel',mode,key,lambda:http(key,200,['literal','unicode','wide','amount'][i%4]))
        for fld in ('answer','document'):
            for q in spec['invalid']:
                key='reject-'+fld+'-'+q['id']
                want=413 if q['id'] in ('chars','bytes') else 400
                attempt('http_reject',mode,key,lambda:http(key,want))
        for key,want in {'no-route':404,'other-origin':403,'bad-mime':415,'non-object':400,'missing-field':400,'malformed':400,'bad-type':400}.items():
            attempt('http_reject',mode,key,lambda:http(key,want))
        for kind in (['standard']+(['maxboth','maxbytes','maxrow'] if mode=='exe' else [])):
            root=area/('web-'+mode+'-'+kind)
            keys=[key+'-'+w for w in ('1440','390') for key,q in index.items() if q['may_cli_text'] or key=='many'] if kind=='standard' else [kind+'-1440']
            attempt('browser_sessions',mode,kind,websession)
            for key in keys:attempt('browser',mode,key,lambda:web(key))
            if kind=='standard':
                for fld in ('answer','document'):
                    for q in spec['invalid']:
                        attempt('browser_reject',mode,fld+'-'+q['id'],lambda:negative(q['id'],fld))
    def update():
        before=inventory(root/'current')
        expected={'spanver.exe':identity['exe']} if mode=='exe' else identity['files']
        assert before==read(root/'current.previous.sha256.json') and inventory(root/'candidate')==expected
        assert before!=expected and all(before[k]==v for k,v in expected.items()) and len(before)==len(expected)+1
        assert read(root/'run/manifest.out')==expected
        assert read(root/'run/manifest.json')['exit']==0
        if k=='bad':
            assert read(root/'run/install.json')['exit']==2
            return inventory(root/'current.previous')==before and not (root/'current.replaced').exists()
        assert read(root/'run/install.json')['exit']==read(root/'run/rollback.json')['exit']==0
        assert read(root/'run/install.out')['updated'] is True and read(root/'run/rollback.out')['rolled_back'] is True
        return inventory(root/'current.replaced')==before and inventory(root/'current.rollback-replaced')==expected
    for mode in ['zip310','exe']:
        for k in ['valid','bad']:
            root=area/('update-'+mode+'-'+k)
            attempt('update',mode,k,update)
    def summary(label):
        row=read(area/'progress'/(label+'.json'))
        assert row==current['series'][label] and row['ok']
        if label.startswith('service-'):
            target=area/('http-'+label[len('service-'):])/'server.json'
        else:target=area/label/'complete.json'
        return row['sha']==sha(target)
    current=read(area/'execution.json')
    for key in current['sequence']:attempt('receipts','all',key,lambda:summary(key))
    attempt('artifact_bytes','zip','size',lambda:identity['zip_bytes']<=600000)
    attempt('artifact_bytes','exe','size',lambda:identity['exe_bytes']<=9000000)
    attempt('files_in_place','zip','copies',lambda:inventory(area/'package')==identity['files'] and sha(area/'client.zip')==identity['zip'])
    attempt('files_in_place','exe','copy',lambda:sha(area/'client.exe')==identity['exe'])
    assert {k:n for k,(ok,n) in stats.items()}==expected
    report=dict(protocol_version=PROTOCOL,start=sha(area/'start.json'),execution=sha(area/'execution.json'),
        rehearsal=head['rehearsal'],model=name,planned=expected,checks=stats,passed=sum(x[0] for x in stats.values()),
        total=len(logs),failures=failures,token_totals=token_totals,different_streams=token_differences,
        max_cases=max_mem,overflows=overflow,over200=truncated,all_comparable=not failures and current['ok'],
        browser_over200_exercised=bool(truncated),proof_of_quality=False)
    body=io.StringIO()
    writer=csv.DictWriter(body,list(logs[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(logs)
    return report,body.getvalue().encode('utf-8-sig')
def seal(area):
    report,table=replay(area)
    rsha=emit(area/'recount.json',report)
    csv=put(area/'records.csv',table)
    receipt=dict(protocol_version=PROTOCOL,utc=now(),recount=rsha,table=csv,passed=report['passed'],total=report['total'],
       all_comparable=report['all_comparable'],overflows=len(report['overflows']),over200=len(report['over200']),
       token_differences=len(report['different_streams']),protocol_speed_test=False)
    emit(area/'complete.json',receipt)
    return receipt
if __name__=='__main__':
    area=HERE/sys.argv[1]
    r,t=replay(area)
    final=read(area/'complete.json')
    assert read(area/'recount.json')==r and final['recount']==sha(area/'recount.json')
    assert HASH(t)==final['table']==sha(area/'records.csv')
    print(json.dumps(final,sort_keys=True))
    print('Checks',r['checks'],'failures',r['failures'][:20])
    if not r['all_comparable']:raise SystemExit(2)
