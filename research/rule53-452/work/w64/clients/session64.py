"""One consecutive service group, including a constrained real browser, per arm."""
from calls64 import *
def browser_tasks(spec,kind):
    if kind=='standard':
        selected=[q['id'] for q in spec['valid'] if q['may_cli_text'] or q['id']=='many']
        assert selected==['literal','amount','roles','wide','unicode','quotes','linefeeds','many']
        return [[label,w,h,'keyboard' if (j+i)%2==0 else 'mouse']
           for i,(w,h) in enumerate([(1440,900),(390,844)]) for j,label in enumerate(selected)]
    assert kind in ('maxboth','maxbytes','maxrow')
    return [[kind,1440,900,'mouse']]
def browser(area,identity,base,mode,kind):
    folder=ensure_dir(area/('web-'+mode+'-'+kind))
    spec,idx=staged(area)
    tasks=browser_tasks(spec,kind)
    job=dict(inputs=str(area/'inputs'),input_sha=sha(area/'inputs/spec.json'),model=identity['model'],
        page=identity['ui']['page'],tasks=tasks,negative=kind=='standard')
    emit(folder/'job.json',job)
    command=[os.environ['NODE63'],str(HERE/'browser64.cjs')]
    data,info=bin_call(folder,'browser',command,browser=True,timeout=960)
    emit(folder/'browser.json',info)
    row=read(folder/'result.json') if (folder/'result.json').exists() else {}
    def evidence(task):
        id,width,height,action=task
        key=id+'-'+str(width)
        dom=read(folder/(key+'-state.json'))
        assert dom in row['submitted'] and dom['action']==action and dom['id']==id
        assert dom['entry']['viewport']==dom['view']['viewport']==width
        r=folder/(key+'-reply.json')
        j=folder/(key+'-save.json')
        assert sha(r)==dom['raw_sha'] and sha(j)==dom['export_sha'] and read(r)==read(j)
        if dom['screen']:assert sha(folder/(key+'.png'))==dom['screen']
        selected=idx[id]['ui_reference']
        assert dom['reference']==selected
        result=metric(read(r),idx[selected],identity['model'])
        n=result['spans']
        assert dom['visible']==min(n,200) and dom['total']==dom['exported']==n
        assert dom['notice']==(n>200) and dom['request']==200 and dom['reset'] and dom['unicode'] and dom['full']
        assert result['stable']==base['rows'][selected]['stable']
        return dict(key=key,id=id,reference=selected,ok=True,export=True,exact=True,
            overflow=max(dom[t]['overflow'] for t in ('entry','view')),outside=dom['view']['max_outside'],
            truncated=n>200,visible=dom['visible'],screen=dom['screen'],**result)
    records=[]
    for task in tasks:
        try:stat=evidence(task)
        except Exception as e:stat=fail(e)|{'key':task[0]+'-'+str(task[1]),'id':task[0]}
        records.append(stat)
    success=verify_profiles(dict(mode=mode,case=kind,records=records,worker=info),records)
    negatives=row.get('invalid',[])
    failures=row.get('failures',[])
    result=dict(success,negatives=len(negatives),observed_failures=failures,raw=row.get('counters',{}),
        browser=row.get('browser'),playwright=row.get('playwright'),node=row.get('version'),
        exported=sum(q.get('export',False) for q in records),cases_over_200=sum(q.get('truncated',False) for q in records),
        overflow=sum(q.get('overflow',0)>0 for q in records),max_overflow=max((q.get('overflow',0) for q in records),default=0),
        max_outside=max((q.get('outside',0) for q in records),default=0),
        file_limit=info['process_cap']==4*1024**3 and info['group_cap']==5*1024**3,
        local_only=bool(row) and row['counters']['blocked']==0)
    result['ok']=bool(row.get('ok') and success['ok'] and result['file_limit'] and result['local_only'] and info['ok'])
    emit(folder/'complete.json',result)
    return result
def unhandled(e):
    return fail(e)|{'checks':1,'pass':0,'failed':['not completed']}
def run(area,identity):
    evidence={};events=[]
    def record(key,fn):
        assert key not in evidence
        stamp=now()
        try:
            result=fn()
            status={k:result[k] for k in ('ok','checks','pass','failed','exact','streams_equal','tokens','exported','cases_over_200',
                'overflow','max_overflow','max_outside','local_only','negatives','file_limit','port_after','error','reason','at') if k in result}
            status['sha']=sha(area/key/'complete.json')
        except Exception as e:
            result=unhandled(e);status=result
        status=dict(status,start=stamp,end=now())
        evidence[key]=status
        print(key,status['ok'],str(status.get('pass',0))+'/'+str(status.get('checks',0)),status.get('failed'),status.get('reason',''),status['end'],flush=True)
        emit(area/'progress'/(key+'.json'),status)
        events.append(key)
        return result
    base=None
    for version in PYHASH:
        tag='direct-'+version.replace('.','')
        out=record(tag,lambda:direct(area,identity,version,base))
        if version==PRIMARY[0]:base=out
    for mode in MODES:
        record('cli-'+mode,lambda:test_cli(area,identity,base,mode))
        folder=ensure_dir(area/('http-'+mode))
        try:
            with loopback(area,folder,mode):
                record('http-'+mode,lambda:test_http(area,folder,identity,base,mode))
                for kind in (['standard']+(['maxboth','maxbytes','maxrow'] if mode=='exe' else [])):
                    record('web-'+mode+'-'+kind,lambda:browser(area,identity,base,mode,kind))
        except Exception as exc:
            failure=unhandled(exc)
            emit(folder/'incident.json',failure)
            incidents=['http-'+mode,'web-'+mode+'-standard']
            if mode=='exe':incidents.extend('web-exe-'+k for k in ('maxboth','maxbytes','maxrow'))
            for key in incidents:
                if key not in evidence:
                    evidence[key]=failure;events.append(key)
                    emit(area/'progress'/(key+'.json'),failure)
            print(mode,'listener incident',failure,flush=True)
        key='service-'+mode
        try:
            group=read(folder/'server.json')
            summary=dict(ok=group['ok'],checks=1,**{'pass':int(group['ok'])},sha=sha(folder/'server.json'),port_after=group['port_after'])
        except Exception as e:summary=unhandled(e)
        evidence[key]=summary;events.append(key)
        emit(area/'progress'/(key+'.json'),summary)
        if not summary['ok'] and not summary.get('port_after'):
            print('Server startup or release failed. No attempt to evict another listener.',flush=True)
    for mode in ('zip310','exe'):
        for damage in [False,True]:
            record('update-'+mode+('-bad' if damage else '-valid'),lambda:update(area,identity,mode,damage))
    assert len(events)==25
    return dict(protocol_version=PROTOCOL,series=evidence,sequence=events,ok=all(q['ok'] for q in evidence.values()))
