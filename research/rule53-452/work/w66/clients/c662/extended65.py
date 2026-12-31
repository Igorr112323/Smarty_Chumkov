"""Extension for future runs. Retain both original C64.2 coordinate cases and the original smoke evidence."""
from transport65 import *
CR='🛶\r\nНа Пенистой реке в июле запустили 47 пассажирских катеров.\r\n'
DOC='🎭\r\nОсенний праздник в старом театре посетили школьники.\r'
EXTRA={'crproof':(CR,DOC),'lfproof':(demo.lf(CR),demo.lf(DOC))}
def stage_all(root,tier):
    box=mkdir(root/'inputs')
    spec=demo.descriptors(tier,lambda n,b:put(box/n,b))
    for key,(a,d) in EXTRA.items():
        q=dict(id=key,may_cli_text=True,long=False,ui_reference='lfproof')
        for k,s,bom in (('answer',a,True),('document',d,False)):
            raw=s.encode('utf-8-sig' if bom else 'utf8')
            path=demo.filename(key,k)
            q[k]=dict(len=len(s),sha=put(box/path,raw),bytes=len(raw),path=path,bom=bom,
                 ui_len=len(demo.lf(s)),ui_sha=H(demo.lf(s).encode()),tokens=len(s.split()))
        spec['valid'].append(q)
    need(len(spec['valid'])==dict(quick=9,normal=22,full=25)[tier],'profile count')
    emit(box/'spec.json',spec)
    return spec
def full_direct(folder,technical,tier,variant):
    report=direct(folder,technical,tier,variant)
    outputs={}
    for k,(a,d) in EXTRA.items():
        v,r=witness(a,d,technical,True,folder/(k+'.tokens.bin'),variant)
        r['output_sha']=emit(folder/(k+'.json'),v)
        outputs[k]=v
        report['rows'][k]=r
    mapped=projection(dict(unicode=EXTRA['crproof'],linefeeds=EXTRA['lfproof']),
                      dict(unicode=outputs['crproof'],linefeeds=outputs['lfproof']))
    report['extra_mapping']=mapped
    rows=report['rows']
    ctrl=Counter(k for r in rows.values() for k in r['stale_fields_rejected'])
    report.update(inputs=len(rows),changed=sum(r['raw_changed'] for r in rows.values()),
                  controls=dict(ctrl),order_checked=sum(bool(r['observed']) for r in rows.values()),
                  integration_discriminated=all(ctrl[k]>0 for k in ('n_spans','answer_risk','reliability')))
    report['shift_proved']=any(x['nonempty'] and not x['direct_intervals_equal'] and x['all_span_fields_match'] and
             x['risk_equal'] and x['share_equal'] for x in (report['mapping'],mapped))
    report['tokens']=sum(r['tape']['tokens'] for r in rows.values())
    report['feature_count']=sum(r['tape']['values'] for r in rows.values())
    report['feature_names']=list(CHANNELS)
    emit(folder/'combined.json',report)
    return report
def gui_tasks(spec,mode):
    keys=[x['id'] for x in spec['valid'] if x['may_cli_text'] or x['id']=='many']
    result=[[k,w,h,'keyboard' if (i+j)%2==0 else 'mouse'] for i,(w,h) in enumerate(((1440,900),(390,844))) for j,k in enumerate(keys)]
    if mode=='exe':
        result.extend([q['id'],1440,900,'mouse'] for q in spec['valid'] if q['id'] in ('maxboth','maxbytes','maxrow'))
    return result
def verify_gui(folder,mode,spec,reference,identity):
    status=read(folder/'process.json')
    need(status['exit']==0 and not status['timeout'],'browser failed')
    need(status['process_cap']==4*1024**3 and status['group_cap']==5*1024**3,'browser job')
    result=read(folder/'result.json')
    expected=gui_tasks(spec,mode)
    need(result['ok'] and not result['failures'] and not result['pageErrors'],'browser assertions')
    need(result['service']==ORIGIN and result['expected']==len(expected)==len(result['submitted']),'browser scope')
    c=result['counters']
    need(not c['blocked'] and not c['crashes'] and c['posts']==len(expected),'unexpected browser activity')
    failures={(f['field'],f['id']) for f in result['invalid'] if f['hidden'] and f['retained'] and f['error'] and f['posts']==0}
    need(len(failures)==len(result['invalid'])==2*len(spec['invalid']) and
         failures=={(f,q['id']) for f in ('document','answer') for q in spec['invalid']},'negative browser controls')
    inputs,_,idx,values=cases(folder.parent)
    observations=[]
    for task,r in zip(expected,result['submitted'],strict=True):
        label,width,height,action=task
        key=label+'-'+str(width)
        need(r['id']==label and r['key']==key and r['action']==action,'browser case')
        need(read(folder/(key+'-state.json'))==r,'browser state')
        source=idx[label]['ui_reference']
        answer,doc=values[source]
        need((answer,doc)==tuple(demo.lf(x) for x in values[label]),'browser normalized pair')
        original=local(folder/(key+'-reply.json'),r['raw_sha'])
        exported=local(folder/(key+'-save.json'),r['export_sha'])
        reply=strict(original)
        need(reply==strict(exported),'browser export')
        need(reference['rows'][source]['rule_variant']==identity['rule_variant'],'GUI rule binding')
        detail=compare(reply,reference['rows'][source],answer,doc)
        n=detail['spans']
        need(r['request']==200 and all(r[x] for x in ('reset','full','unicode')),'browser status')
        need(r['total']==r['exported']==n and r['visible']==min(200,n) and r['notice']==(n>200) and r['keyboard']==(n>0),'browser visibility')
        need(all(r[k]['viewport']==width for k in ('view','entry')),'viewport')
        if r['screen']:local(folder/(key+'.png'),r['screen'])
        observations.append(dict(id=label,key=key,visible=r['visible'],exported=n,reference=source,
            overflow=max(r[k]['overflow'] for k in ('entry','view')),outside=r['view']['max_outside'],**detail))
    max_out=max(x['outside'] for x in observations)
    max_over=max(x['overflow'] for x in observations)
    checks=len(observations)+len(failures)+1
    return dict(total=checks,passed=checks,ok=True,local_only=True,observations=observations,
          failed=[],visible=sum(x['visible'] for x in observations),exported=sum(x['exported'] for x in observations),
          max_overflow=max_over,max_outside=max_out,layout_ok=not max_over and not max_out,
          mapping_checked=all(x in {r['id'] for r in observations} for x in ('crproof','lfproof','unicode','linefeeds')),
          shift_proved=reference['shift_proved'],page=identity['page'],negative=len(failures))
