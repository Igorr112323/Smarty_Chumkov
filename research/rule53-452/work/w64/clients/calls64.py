"""Real process, loopback and CLI measurements on registered artificial client inputs."""
from static64 import *
import socket,http.client,time,math,threading,contextlib
from concurrent.futures import ThreadPoolExecutor
import owner64 as process
from specimens64 import pairs,invalid
HOST='localhost:8765'
LOCAL=('127.0.0.1',8765)
ORIGIN='http://'+HOST
GOOD={'contradiction','entity','number','omission','scope','temporal','unsupported_addition'}
CHANNELS=['attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass']
MODES=['zip310','zip312','exe']
def outbound(event,args):
    if event in ('socket.connect','socket.bind','socket.sendto'):
        if args[-1]!=LOCAL:raise PermissionError('test listener only')
    if event=='socket.getaddrinfo' and args[:2]!=LOCAL:
        raise PermissionError('only numeric loopback 8765')
def fail(exc):
    import traceback
    frame=traceback.extract_tb(exc.__traceback__)[-1]
    return dict(ok=False,error=type(exc).__name__,reason=str(exc)[:170],at=Path(frame.filename).name+':'+str(frame.lineno))
def stable(r):
    meta=dict(r['meta'])
    meta.pop('elapsed_ms')
    return dict(r,meta=meta)
def metric(record,input_case,name):
    v=record
    m=v['meta']
    def unit(x):
        return type(x) in (float,int) and 0<=x<=1 and math.isfinite(x)
    assert m['method']==name and m['backend']=='compact'
    assert m['answer_len']==input_case['answer']['len'] and m['doc_len']==input_case['document']['len']
    assert m['tokens']==input_case['answer']['tokens'] and m['n_spans']==len(v['spans'])
    assert type(m['elapsed_ms']) in (int,float) and m['elapsed_ms']>=0 and math.isfinite(m['elapsed_ms'])
    assert m['offsets']=='unicode-zero-based-inclusive' and m['token_features']==CHANNELS
    assert len(m['token_feature_means'])==5 and all(math.isfinite(x) for x in m['token_feature_means'])
    assert unit(m['mean_token_risk']) and m['ai_authorship_verified'] is False
    assert m['ai_share_calibrated'] is True and m['ai_share_validation_accepted'] is True
    assert unit(v['answer_risk']) and unit(v['ai_share']) and unit(m['reliability']) and unit(m['ai_share_raw'])
    assert m['reliability']==round(1-v['answer_risk'],6)
    assert m['score_is_probability'] is False and m['confidence_calibrated'] is False
    if input_case['long']:assert m['path'].startswith('E2-') and m['detector']=='Q-18651'
    else:assert m['path']=='plugin64' and m['detector']==name
    prev=-1
    for s in v['spans']:
        left,right=s['start'],s['end']
        assert type(left)==type(right)==int and prev<left<=right<m['answer_len']
        assert s['type'] in GOOD and unit(s['confidence']) and unit(s['risk'])
        prev=right
    assert v['answer_risk']==round(max((s['risk'] for s in v['spans']),default=0),4)
    return dict(stable=digest(stable(v)),intervals=digest([[s['start'],s['end']] for s in v['spans']]),
         spans=len(v['spans']),tokens=m['tokens'],backend=m['backend'],route=m['path'],
         elapsed_ms=m['elapsed_ms'],schema=True)
def interpreted(release,version):
    symbol="import sys,runpy;sys.path.insert(0,sys.argv.pop(1));sys.argv[0]='spanver';runpy.run_module('spanver',run_name='__main__')"
    return [str(interpreters()[version]),'-I','-B','-S','-X','utf8','-c',symbol,str(release)]
def command(area,mode):
    if mode=='exe':return [str(area/'client.exe')]
    return interpreted(area/'package',dict(zip310=PRIMARY[0],zip312=PRIMARY[1])[mode])
def staged(area):
    spec=read(area/'inputs/spec.json')
    return spec,{q['id']:q for q in spec['valid']}
def bin_call(dest,key,cmd,want=0,timeout=240,*,browser=False,cwd=None):
    assert re.fullmatch('[a-zA-Z0-9_-]+',key)
    out,err,info=process.process(cmd,cwd or dest,browser=browser,timeout=timeout)
    info.update(ok=info['exit']==want,expected=want,out=put(dest/(key+'.out'),out),err=put(dest/(key+'.err'),err))
    return out,info
def save_once(dst,key,fn):
    assert re.fullmatch('[a-zA-Z0-9_-]+',key)
    try:
        info=fn()
        assert type(info['ok'])==bool
    except Exception as exc:
        info=fail(exc)
    info.update(key=key)
    emit(dst/(key+'.json'),info)
    return info
def verify_profiles(data,entries):
    return {'checks':len(entries),'pass':sum(row['ok'] for row in entries),'ok':bool(entries) and all(row['ok'] for row in entries),
        'failed':[row['key'] for row in entries if not row['ok']],**data}
def direct(area,identity,v,reference=None):
    spec,idx=staged(area)
    name='direct-'+v.replace('.','')
    root=ensure_dir(area/name)
    exe=interpreters()[v]
    assert sha(exe)==PYHASH[v]
    cmd=[exe,'-I','-B','-S','-X','utf8',HERE/'direct64.py',area/'package',area/'inputs',root]
    buf,inv=bin_call(root,'worker',cmd,timeout=900)
    emit(root/'worker.json',inv)
    rows={}
    for label,q in idx.items():
        path=root/(label+'.json')
        try:
            row=read(path)
            assert row['id']==label and row['version']==identity['version'] and row['python']==v
            m=metric(row['output'],q,identity['model'])
            tok=row.get('tokens',{})
            valid=bool(tok) and tok['tokens']==m['tokens'] and tok['features']==5*m['tokens']
            if reference:
                exact=m['stable']==reference['rows'][label].get('stable')
                same_stream=bool(valid and tok['stream']==reference['rows'][label].get('stream'))
            else:exact=True;same_stream=bool(valid)
            m.update(ok=bool(valid and exact),token_check=bool(valid),exact=exact,source=sha(path),stream=tok.get('stream'),same_stream=same_stream)
            if not valid:m['tokens_error']=row.get('tokens_error')
        except Exception as exc:m=fail(exc)
        rows[label]=dict(key=label,**m)
    total=verify_profiles(dict(version=v,exe=sha(exe),worker=inv,rows=rows),list(rows.values()))
    total['ok']=total['ok'] and inv['ok']
    total['exact']=sum(x.get('exact',False) for x in rows.values())
    total['streams_equal']=sum(x.get('same_stream',False) for x in rows.values())
    total['tokens']=sum(x.get('tokens',0) for x in rows.values() if x.get('token_check'))
    emit(root/'complete.json',total)
    return total
def test_value(info,body,label,idx,identity,base):
    m=metric(json.loads(body),idx[label],identity['model'])
    same=m['stable']==base.get('rows',{}).get(label,{}).get('stable')
    return dict(info,**m,ok=same and info['ok'],reference=label,exact=same)
def test_cli(area,identity,base,mode):
    spec,idx=staged(area)
    folder=ensure_dir(area/('cli-'+mode))
    source=area/'inputs'
    cmd=command(area,mode)
    rows=[]
    def one(key,args,want=0,label=None,other=''):
        def run():
            data,stat=bin_call(folder,key,[*cmd,*args],want)
            try:
                if want==2:
                    valid=bool(json.loads(data).get('error'))
                elif other=='version':valid=data.decode().strip()=='spanver '+identity['version']
                elif other=='lex':
                    r=json.loads(data);valid='spans' in r and 0<=r['answer_risk']<=1
                else:return test_value(stat,data,label,idx,identity,base)
                return dict(stat,ok=stat['ok'] and valid)
            except Exception as e:return dict(stat,**fail(e))
        rows.append(save_once(folder,key,run))
    akey='--answer-file';dkey='--document-file'
    def files(pa,pd):return ['verify',akey,pa,dkey,pd,'--json']
    def text(a,d):return ['verify','--answer-text',a,'--document-text',d,'--json']
    one('version',['--version'],other='version')
    for name,a,d in pairs():
        rec=idx[name]
        one('file-'+name,files(source/rec['answer']['path'],source/rec['document']['path']),label=name)
        if rec['may_cli_text']:one('text-'+name,text(a,d),label=name)
    for target in ('answer','document'):
        for q in spec['invalid']:
            pair={k:source/idx['amount'][k]['path'] for k in ('answer','document')}
            pair[target]=source/q['path']
            one('reject-'+target+'-'+q['id'],files(pair['answer'],pair['document']),2)
    raw='Годовая подписка оформлена.'
    one('lexical',[*text(raw,raw),'--backend','lexical'],other='lex')
    one('missing-weights',[*text(raw,raw),'--backend','model'],2)
    out=verify_profiles(dict(mode=mode,exit_codes=[x.get('exit') for x in rows],exact=sum(x.get('exact',False) for x in rows)),rows)
    emit(folder/'complete.json',out)
    return out
def ensure_port(wait=0.):
    end=time.monotonic()+wait
    while True:
        try:
            with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as probe:
                probe.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
                probe.bind(LOCAL)
            return True
        except OSError as error:
            if error.winerror not in (10013,10048) or time.monotonic()>=end:raise
            time.sleep(.5)
@contextlib.contextmanager
def loopback(area,folder,mode):
    ensure_port()
    command_line=[*command(area,mode),'serve','--host','localhost','--port','8765']
    rec={'mode':mode,'address':'http://localhost:8765','owned':False,'port_after':False}
    try:
        with process.isolated(command_line,folder) as (p,mem):
            banner=process.firstline(p,65)
            assert banner=='Spanver  http://localhost:8765/  (compact)' and p.poll() is None
            rec.update(banner=banner,owned=True)
            try:yield
            finally:rec.update(mem(),alive=p.poll() is None)
        rec.update(port_after=ensure_port(150.))
    finally:
        rec.update(ok=bool(rec['owned'] and rec['port_after'] and rec.get('alive')))
        emit(folder/'server.json',rec)
def request(method,path,code,body=None,mime='application/json',origin=ORIGIN):
    con=http.client.HTTPConnection(*LOCAL,timeout=190)
    try:
        headers={'Host':HOST,'Origin':origin,'Content-Type':mime}
        if body is not None and not isinstance(body,bytes):body=js(body)
        con.request(method,path,body,headers)
        res=con.getresponse()
        payload=res.read()
        result=dict(method=method,path=path,code=res.status,want=code,body=HASH(payload),bytes=len(payload),
             headers={k:v for k,v in res.getheaders() if k.lower() not in ('date','server')})
        try:
            assert res.status==code,(res.status,code)
            assert res.getheader('Cache-Control')=='no-store' and res.getheader('X-Content-Type-Options')=='nosniff'
            assert res.getheader('Referrer-Policy')=='no-referrer'
            assert "connect-src 'self'" in res.getheader('Content-Security-Policy')
            assert int(res.getheader('Content-Length'))==len(payload)
            typ='text/html' if path=='/' and code==200 else 'application/json'
            assert res.getheader('Content-Type')==typ+'; charset=utf-8'
            if code>=400:assert json.loads(payload)['error']
            result['ok']=True
        except Exception as e:result.update(fail(e))
        return payload,result
    finally:
        con.close()
def test_http(area,folder,identity,base,mode):
    spec,idx=staged(area)
    records={k:{'answer':a,'document':d} for k,a,d in pairs()}
    errors=invalid()
    rows=[]
    def check(key,method='POST',path='/verify',want=200,payload=None,label=None,**args):
        def run():
            body,info=request(method,path,want,payload,**args)
            assert info['body']==put(folder/(key+'.body'),body)
            try:
                if label:return test_value(info,body,label,idx,identity,base)
                if path=='/health':
                    assert json.loads(body)==dict(status='ok',service='spanver',backend='compact')
                if path=='/' and want==200:
                    assert HASH(body)==identity['ui']['page']
                return info
            except Exception as e:return dict(info,**fail(e))
        return save_once(folder,key,run)
    rows.append(check('health','GET','/health'))
    rows.append(check('page','GET','/'))
    for label,payload in records.items():
        rows.append(check('post-'+label,payload=payload,label=label))
    rows.append(check('bom',payload=b'\xef\xbb\xbf'+js(records['unicode']),label='unicode'))
    for target in ('document','answer'):
        for item,raw in errors.items():
            body=dict(records['amount'])
            if item=='notutf8':
                body[target]='__BAD_UTF8__'
                body=js(body).replace(b'__BAD_UTF8__',raw)
            else:body[target]=raw.decode('utf8')
            want=413 if item in ('chars','bytes') else 400
            rows.append(check('reject-'+target+'-'+item,want=want,payload=body))
    rows.extend([check('no-route','GET','/bad-route',404),check('bad-mime',want=415,payload=b'{}',mime='text/plain'),
        check('other-origin',want=403,payload=b'{}',origin='http://localhost:8766'),check('non-object',want=400,payload=b'[]'),
        check('missing-field',want=400,payload={'answer':'Слово'}),check('malformed',want=400,payload=b'{'),
        check('bad-type',want=400,payload={'answer':None,'document':'Справка'})])
    def concurrent(i):
        tag=('literal','unicode','wide','amount')[i%4]
        return check('parallel-'+str(i),payload=records[tag],label=tag)
    with ThreadPoolExecutor(max_workers=4) as group:rows.extend(group.map(concurrent,range(12)))
    status=verify_profiles(dict(mode=mode,parallel=12,workers=4,codes=[r.get('code') for r in rows],
        exact=sum(r.get('exact',False) for r in rows)),rows)
    emit(folder/'complete.json',status)
    return status
def copied_tree(current,source,kind):
    ensure_dir(current)
    if kind=='exe':
        put(current/'spanver.exe',source.read_bytes())
    else:
        for key,h in inventory(source).items():
            assert put(current/key,(source/key).read_bytes())==h
    return inventory(current)
def update(area,identity,mode,damage):
    assert mode in ('zip310','exe')
    key='update-'+mode+('-bad' if damage else '-valid')
    dest=ensure_dir(area/key)
    current,candidate,stage=dest/'current',dest/'candidate',dest/'run'
    source=area/('client.exe' if mode=='exe' else 'package')
    assert checked(dest).parent==area and not any(dest.iterdir())
    ensure_dir(stage)
    baseline=copied_tree(current,source,mode)
    put(current/'Прежнее состояние.txt','Служебная копия вымышленной установки.\n'.encode('utf8'))
    identical=copied_tree(candidate,source,mode)
    before=inventory(current)
    expected={'spanver.exe':identity['exe']} if mode=='exe' else identity['files']
    assert baseline==identical==expected and before!=expected
    cmd=command(area,mode)
    assert checked(source).parent==area and source not in (current,candidate)
    assert all(checked(p).parent==dest for p in (current,candidate,stage))
    calls=[]
    def run(label,argv,want=0):
        assert dest.resolve().parent==area and checked(dest)==dest and current.parent==candidate.parent==dest
        for path in (current,candidate):
            assert checked(path).is_dir() and path.resolve()==path
            assert path!=dest and dest in path.parents
            inventory(path)
        out,rec=bin_call(stage,label,[*cmd,*argv],want)
        emit(stage/(label+'.json'),dict(rec,key=label))
        calls.append(dict(rec,key=label))
        assert rec['ok']
        return out.decode('utf8').strip()
    generated=json.loads(run('manifest',['update-manifest','--directory',candidate]))
    assert generated==identical
    manifest=dest/'test-manifest.json'
    independent=dict(expected)
    if damage:
        first=sorted(independent)[0]
        independent[first]='0'*64
        assert independent!=expected
    emit(manifest,independent)
    assert all(checked(p).parent==dest for p in (current,candidate,stage,manifest))
    result=run('install',['update','--current',current,'--candidate',candidate,'--sha256-manifest',manifest],2 if damage else 0)
    previous=dest/'current.previous'
    displaced=dest/'current.replaced'
    oldmanifest=dest/'current.previous.sha256.json'
    assert read(checked(oldmanifest))==before and inventory(previous)==before and inventory(candidate)==expected
    afterinstall=inventory(current)
    if damage:
        assert 'sha-256' in result.lower() and afterinstall==before and not displaced.exists()
        state=dict(rejected=True,current_intact=True,backup=True,candidate_intact=True)
    else:
        msg=json.loads(result)
        assert msg['updated'] is True and msg['version']=='spanver '+identity['version']
        assert afterinstall==expected and inventory(displaced)==before
        rollback=json.loads(run('rollback',['rollback','--current',current]))
        assert rollback['rolled_back'] is True and inventory(current)==before and inventory(candidate)==expected
        assert inventory(checked(dest/'current.rollback-replaced'))==expected and inventory(displaced)==before
        state=dict(updated=True,backup=True,rolled_back=True,candidate_intact=True,displaced=True)
    output=verify_profiles(dict(case=key,mode=mode,negative=damage,prior=digest(before),new=digest(expected),
           after=digest(afterinstall),retained=digest(inventory(current)),calls=calls,files=len(expected),**state),calls)
    emit(dest/'complete.json',output)
    return output
