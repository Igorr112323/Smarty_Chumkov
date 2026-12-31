"""Reconcile an incomplete browser session. No full receipt is created. All original tests stay failed or absent where recorded."""
import evidence65 as ev
from pathlib import Path
import os,sys
C=ev.U/'clients/c653'
B=C/'run-rf-vessel9'
OUT=ev.O/'engineering'
START='43137fdf207bec178dc1885646a4ff18762600a5cdd0f8a21015d9388f5c0b7e'
STOP='b9493a7d0c4de0db96e2ecae0af16d087977783ae6f1f8822aeea8680dbd92dc'
PLAN='dbcbe7661b2dad7d7d372a8345548a3f35bf5db2850f117bbb789c7b1c110dd8'
PORT='1b04058269d0b0367b50092ecd39b00ee851f81d7de21c066224151e283fb48c'
def prevent(event,args):
    if event.startswith('subprocess.')or event.startswith('socket.')or event in ('os.system','os.exec','os.startfile','os.spawn','os.remove','os.rmdir','os.rename'):
        raise RuntimeError('archive only')
    if event=='open'and isinstance(args[0],(str,bytes)):
        p=Path(os.fsdecode(args[0]))
        if p.suffix in ('.jsonl','.parquet') or p.name=='splits.json':raise RuntimeError('data path')
        if args[-1]&(os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_RDWR|os.O_APPEND):assert OUT in p.parents
        if p.suffix in ('.py','.pyc') and 'spanver'in p.parts and 'package' in p.parts:
            assert not any(m=='spanver'or m.startswith('spanver.')for m in sys.modules)
sys.addaudithook(prevent)
ev.validate()
ev.check(ev.D/'incomplete/plan.md',PLAN)
port=ev.read(ev.D/'incomplete/network.json',PORT)
assert port['listening']==0 and port['port']==8765 and port['subsequent_check']
pinned=ev.read(B/'start.json',START)
for n,sig in pinned['controls'].items():ev.check(C/n,sig)
assert not (B/'complete.json').exists()
incident=ev.read(B/'incident.json',STOP)
assert incident['partial'] and incident['failure']['reason']=='process failure in gui-exe'
sys.path.insert(0,str(C))
from extended65 import *
from recount65 import summarise
def incomplete(folder,spec,reference,identity):
    assert not(folder/'complete.json').exists()
    result=ev.read(folder/'result.json','da6b476db03132db9f7b12ee7638784448a512de0e8afe2dd7475ba4658f34da')
    status=ev.read(folder/'process.json','5dd7eddb2c6e667e4cf768865595d2f147300fa1dbc877c601a14379a70e5615')
    progress=ev.check(folder/'progress.ndjson','42cd7680c3a7d2c1ea04a840300bd5f65c1807cd1896cd7a050629e874a6ebce')
    steps=[strict(x)for x in progress.read_bytes().splitlines()]
    plan=gui_tasks(spec,'exe')
    assert result['expected']==len(plan)==29 and not result['ok']and len(result['submitted'])==28
    assert result['counters']['posts']==29 and result['counters']['crashes']==1 and not result['counters']['blocked']
    assert not status['timeout']and status['exit']==1 and status['peak_process']==status['process_cap']==4*1024**3
    assert result['service']==ORIGIN and len(result['failures'])==1
    failed=result['failures'][0]
    assert plan[-1][0]==failed['id']=='maxrow' and plan[-1][1]==failed['width']==1440
    assert steps[-2]['event']=='tab-crash'and steps[-3]=={'key':'maxrow-1440','event':'response-200'}
    assert steps[-1]['error']==failed and 'Page crashed'in failed['reason']
    expected=plan[:len(result['submitted'])]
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
    return dict(successful_tasks=len(observations),planned_tasks=len(plan),negative=len(failures),
        observed=observations,status=status,completed=False,layout_ok=False,crash=True,overall_check=False,
        verified_output_on_last=False,reported_http_status=200)
def reconcile(root,head):
    init=strict(local(root/'start.json',head))
    identity=init['identity']
    tier=init['tier']
    need(inventory(root/'package')==identity['files'],'staged files changed')
    variant=staged_rule(root,identity)
    if 'exe' in init['arms']:
        need(inventory(root/'binary')=={'spanver.exe':identity['exe']},'staged EXE')
    src,spec,idx,txt=cases(root)
    need(H(local(src/'spec.json'))==init['spec'],'changed examples')
    results={}
    reports={}
    known={}
    def captured(path):
        raw=local(path)
        known[path.relative_to(root).as_posix()]=H(raw)
        return raw
    def log(path):return strict(captured(path))
    captured(src/'spec.json')
    for bad in spec['invalid']:need(H(captured(src/bad['path']))==bad['sha'],'invalid example identity')
    for key in init['references']:
        folder=root/('direct-'+key)
        profile=log(folder/'process.json')
        need(profile['exit']==0 and not profile['timeout'],'direct exit')
        data=log(folder/'combined.json')
        need(set(data['rows'])==set(idx) and data['python']=='.'.join(map(str,ACTUAL[key])),'direct scope')
        seen=Counter()
        forms={}
        for k,row in data['rows'].items():
            f=captured(folder/(k+'.json'))
            need(H(f)==row['output_sha'],'direct file')
            v=strict(f)
            forms[k]=v
            tape=captured(folder/(k+'.tokens.bin'))
            need(H(tape)==row['tape']['sha256'] and len(tape)==row['tape']['size'],'token tape')
            checked_summary=check_tape(tape,txt[k][0],v['meta'])
            need(checked_summary['tokens']==row['tape']['tokens'] and row['tape']['values']==5*checked_summary['tokens'],'feature totals')
            need(row['route']==row['meta_path'] and row['rule_variant']==variant,'direct variant and path')
            need(validate(v,*txt[k],row['route'],variant)==row['stable'] and js(v['spans'])==js(row['transformed']),'transformed spans')
            bad=stale_controls(v,*txt[k],row['raw'],row['route'],variant)
            seen.update(bad)
            need(bad==row['stale_fields_rejected'] and row['raw_changed']==(js(row['raw'])!=js(v['spans'])),'control')
            if k in ('literal','amount','prefix','whole','veto','unicode','linefeeds','crproof','lfproof'):
                need(call_order(row['observed']),'public call trace')
        need(dict(seen)==data['controls'] and data['order_checked']==9,'controls')
        need(data['mapping']==projection(txt,forms),'mapping')
        need(data['extra_mapping']==projection({'unicode':txt['crproof'],'linefeeds':txt['lfproof']},
            {'unicode':forms['crproof'],'linefeeds':forms['lfproof']}),'additional mapping')
        need(all(identity['files'][v['path']]==v['sha256'] for v in data['origins'].values()),'direct origins')
        tokens=sum(len(a.split()) for a,d in txt.values())
        need(tokens==data['tokens'] and data['feature_count']==5*tokens and tuple(data['feature_names'])==CHANNELS,'features')
        reports[key]=data
        results['direct-'+key]=dict(complete=True,**metadata_log(data),extra_mapping=data['extra_mapping'],
                 rule_variant=variant,meta_paths={name:row['meta_path'] for name,row in data['rows'].items()},
                 shift_proved=data['shift_proved'],passed=len(forms),total=len(idx),tokens=tokens,features=5*tokens,channels=list(CHANNELS))
    ref=reports[init['references'][0]]
    comparison=compare_abi(root,reports)
    equivalence=comparison['passed'] if comparison['checked'] else True
    assert len(results)==2 and equivalence and all(r['integration_discriminated']for r in reports.values())
    services={}
    for arm in init['arms']:
        a=log(root/('http-'+arm)/'server.json')
        assert a['owned'] and a['alive']
        assert a['ok']==a['port_after']==(arm!='exe')
        services[arm]=a
    exc=None
    for arm in init['arms']:
        expected=reports['zip310'] if arm=='exe' else reports[arm]
        for suite in init['suites']:
            if suite=='direct':continue
            label=suite+'-'+arm
            place=root/label
            if label=='gui-exe':
                exc=incomplete(place,spec,expected,identity)
                continue
            result=log(place/'complete.json')
            if suite=='gui':
                need(result==verify_gui(place,arm,spec,expected,identity),'browser result')
                captured(place/'result.json')
                captured(place/'process.json')
                compact={k:v for k,v in result.items() if k!='observations'}
            else:
                need(suite in ('cli','http'),'invalid suite')
                is_cli=suite=='cli'
                flags=sum(r['may_cli_text'] for r in idx.values())
                nameset=set()
                if is_cli:
                    nameset.update(['version','lexical','missing-weights'])
                    nameset.update('text-'+k for k in idx if idx[k]['may_cli_text'])
                    nameset.update('file-'+k for k in idx)
                else:
                    nameset.update('health page bom missing no-route other-origin mime array syntax type'.split())
                    nameset.update('post-'+k for k in idx)
                nameset.update('reject-'+field+'-'+q['id'] for field in ('answer','document') for q in spec['invalid'])
                need(set(result['records'])==nameset and len(nameset)==result['total'],'client labels')
                successes=0
                for k,h in result['records'].items():
                    rec=log(place/(k+'.json'))
                    need(stamp(rec)==h,'case metadata')
                    if not rec['ok']:continue
                    if is_cli:
                        payload=captured(place/(k+'.out'))
                        need(rec['stdout']==H(payload) and rec['stderr']==H(captured(place/(k+'.err'))),'CLI bytes')
                        need(rec['exit']==rec['want'] and not rec['timeout'],'CLI process')
                    else:
                        payload=captured(place/(k+'.body'))
                        need(rec['body_sha']==H(payload) and rec['status']==rec['want'],'HTTP receipt')
                    key='unicode' if k=='bom' else k.partition('-')[2] if k.startswith(('text-','file-','post-')) else None
                    if key:
                        value=compare(strict(payload),expected['rows'][key],*txt[key])
                        need(all(rec[t]==v for t,v in value.items()),'receipt reference')
                    elif k=='page':need(H(payload)==identity['page'],'client page')
                    elif k=='version':need(payload.decode('utf-8').strip()=='spanver 0.2.3','version')
                    elif rec['want'] not in (0,200):need(strict(payload).get('error'),'refusal')
                    successes+=1
                need(successes==result['passed'] and (successes==len(nameset))==result['ok'],'section totals')
                compact={k:result[k] for k in ('ok','total','passed','failed')}
            results[label]=compact
    return results,services,comparison,exc,known
def main():
    assert pinned['arms']==['zip310','zip312','exe'] and pinned['suites']==['direct','cli','http','gui']
    assert pinned['synthetic_only'] and not pinned['technical'] and pinned['tier']=='full'
    rule=ev.read(ev.U/'qualification/release.json','95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd')
    assert pinned['identity']['rule_variant']==rule['method'] and pinned['identity']['zip']==rule['zip_sha256']
    assert pinned['identity']['exe']==rule['deployed']['exe']
    code=Path(__file__).read_text(encoding='utf-8')
    original=(C/'recount65.py').read_text(encoding='utf-8')
    original_gui=(C/'extended65.py').read_text(encoding='utf-8')
    assert original[original.index('    init=strict'):original.index("    if 'gui' in init['suites']")]in code
    assert original[original.index("            result=log(place/'complete.json')"):original.index("    complete=init")]in code
    assert original_gui[original_gui.index('    failures={('):original_gui.index('    max_out=max')]in code
    quick=C/'run-rq-vessel9'
    q=ev.read(quick/'complete.json','efdd38d5a6caa047f97d196095405404b90af5cd09a6be046dc7291ebbc44c16')
    assert q==summarise(quick,q['start'])and q['passed']==q['total']==18 and not q['complete_scope']
    a,services,abi,exc,hashes=reconcile(B,START)
    assert not any(m=='spanver'or m.startswith('spanver.')for m in sys.modules)
    assert len(a)==10 and len(hashes)>400 and abi['passed']
    results=[];layout=[]
    for label,v in a.items():
        suite,arm=label.split('-')
        assert v['passed']==v['total']
        results.append(dict(client=suite,package=arm,verified=v['passed'],expected=v['total'],functional=True,
             layout_ok=v.get('layout_ok'),completed=True,service_ok=services[arm]['ok'] if suite in ('http','gui')else None,
             note='per-section verification'))
    assert exc['negative']==12 and exc['successful_tasks']==28
    results.append(dict(client='gui',package='exe',verified=exc['negative']+exc['successful_tasks'],
               expected=exc['negative']+exc['planned_tasks']+1,functional=False,layout_ok=False,completed=False,
               service_ok=False,note='partial only, final task and overall check unconfirmed'))
    for arm in pinned['arms']:
        folder=B/('gui-'+arm)
        rows=exc['observed'] if arm=='exe'else read(folder/'complete.json')['observations']
        for width in [390,1440]:
            part=[x for x in rows if x['key'].endswith('-'+str(width))]
            layout.append(dict(arm=arm,viewport=width,reviewed=len(part),overflow=sum(q['overflow']>0 for q in part),
                 outside=sum(q['outside']>0 for q in part),max_overflow=max(q['overflow']for q in part),
                 max_outside=max(q['outside']for q in part)))
    files={'interfaces.csv':ev.save(OUT/'interfaces.csv',ev.table(results)),'layout.csv':ev.save(OUT/'layout.csv',ev.table(layout))}
    body=dict(archive_only=True,head=START,incident=STOP,plan=PLAN,later_port=PORT,full_success=False,complete_receipt=False,
        program=ev.sha(Path(__file__)),service=services,comparison=abi,synthetic_records=len(hashes),sha256_inventory=ev.digest(hashes),
        original_quick=ev.sha(quick/'complete.json'),quick_success=q['passed'],verified_sections=len(a),files=files,
        browser_exe={k:v for k,v in exc.items()if k!='observed'},sums_for_reference=[sum(x[k]for x in results)for k in ['verified','expected']])
    print('Partial clients',ev.save(OUT/'partial.json',ev.encoded(body)+b'\n'),body['sums_for_reference'],len(hashes))
if __name__=='__main__':main()
