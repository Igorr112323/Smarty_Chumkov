"""Recount only the dedicated run directory. Never import a staged product."""
from extended65 import *
def summarise(root,head):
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
    if 'gui' in init['suites'] or 'http' in init['suites']:
        for arm in init['arms']:
            service=log(root/('http-'+arm)/'server.json')
            need(service['owned'] and service['alive'] and service['port_after'] and service['ok'],'service ownership')
    for arm in init['arms']:
        expected=reports['zip310'] if arm=='exe' else reports[arm]
        for suite in init['suites']:
            if suite=='direct':continue
            label=suite+'-'+arm
            place=root/label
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
    complete=init['arms']==['zip310','zip312','exe'] and init['suites']==['direct','cli','http','gui'] and tier=='full'
    comparable=equivalence and all(r['integration_discriminated'] for r in reports.values())
    functional=comparable and all(x['passed']==x['total'] for x in results.values())
    shifted=all(r['shift_proved'] for r in reports.values())
    gui='gui' in init['suites']
    layout=all(q['layout_ok'] for k,q in results.items() if k.startswith('gui-')) if gui else None
    ok=functional and (not gui or (layout and shifted))
    return dict(start=head,stage='C65.3',tier=tier,selected_suites=init['suites'],selected_arms=init['arms'],
        synthetic_only=True,technical=identity['technical'],zip=identity['zip'],exe=identity.get('exe'),approval=identity['binding'],
        rule_source=identity['rule_source'],rule_variant=variant,
        comparable=comparable,direct_comparison=comparison,exact_same_abi_required=True,
        direct_equal=(comparison['unequal_stable_outputs']==0 if comparison['checked'] else None),coordinate_shift_proved_with_gui=(shifted and gui),
        layout_ok=layout,results=results,records=known,complete_scope=complete,
        functional_checks=bool(functional),ok=ok,integrated_candidate_scope=complete and not identity['technical'] and ok,
        elapsed_measured=False,contract_metrics=False,feature_schema=SCHEMA,unchanged_clients=identity['clients'],
        token_values_verified=sum(r['feature_count'] for r in reports.values()),passed=sum(x['passed'] for x in results.values()),
        total=sum(x['total'] for x in results.values()))
