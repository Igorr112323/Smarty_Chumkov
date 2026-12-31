"""Trace authorized single-use sessions and independently check fractions. Read aggregates only."""
from evidence65 import *
R=U/'qualification'
E=R/'open'
Y=E/'only'
T=O/'quality/public'
BOUND=Q(3,20)
RELEASE='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'
BIND='530794bf0019a40e6280c591316847fba1df8bd8a13eafb9d27d8d3cd93be411'
ENTRY='52451fb8baa9477fbaa9d7e687e815fae2d9f0276e2e296291e53c77015b5974'
SCOPE=['val','M7','M8']
TYPE='rule53-vessel-2'
def moment(d):
    value=datetime.datetime.fromisoformat(d['utc'])
    assert value.tzinfo and value.utcoffset()==datetime.timedelta(0)
    return value
def steps(a):
    result=a['result']
    assert result['confusion_matrix']is None and not result['authorship_verified']and Q(result['limit'])==BOUND
    assert a['stream']=='3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4'
    assert a['config']=='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
    assert a['account']['pairs']==330 and a['leaveouts']==73
    names=('validation','leave_one_mixture_out','leave_one_source_group_out')
    assert set(result['mechanical'])==set(names) and len(result['synthetic_only'])==4
    rows=[];gates=[]
    for category in ('mechanical','synthetic_only'):
        for key in (names if category=='mechanical'else sorted(result[category])):
            group=result[category][key];total=group['total']
            assert total['n']==(30 if key=='validation'else 60)
            subs=group['steps']
            assert set(subs)==set(str(Q(i,4))for i in range(5))
            for k in ('n','above','unit_count','noncopy_units'):
                assert total[k]==sum(part[k]for part in subs.values())
            for k in ('bias','mae','mean_estimate','mean_target','mean_signal'):
                assert Q(total[k])*total['n']==sum(Q(part[k])*part['n']for part in subs.values())
            assert Q(total['max_error'])==max(Q(part['max_error'])for part in subs.values())
            active=category=='mechanical' and key in names[:2]
            if category=='mechanical':gates.append(total['within'])
            for step in ['total']+[str(Q(i,4))for i in range(5)]:
                part=total if step=='total'else subs[step]
                if step!='total':
                    assert Q(part['mean_target'])==Q(step)and part['n']*5==total['n']
                h=Q(part['max_error'])
                assert 0<=h<=1 and abs(Q(part['bias']))<=Q(part['mae'])<=h
                assert Q(part['mean_estimate'])-Q(part['mean_target'])==Q(part['bias'])
                assert (part['above']==0)==(h<=BOUND)
                assert part['within']==(part['above']==0 and part['max_error_float']<=float(BOUND))
                rows.append(dict(role=category,test=key,step=step,formal=active,count=part['n'],
                     mean_target=part['mean_target'],mean_value=part['mean_estimate'],bias=part['bias'],MAE=part['mae'],
                     worst=part['max_error'],bound=str(BOUND),margin=str(BOUND-h),out_of_range=part['above'],within=part['within']))
    assert len(rows)==42 and result['protocol_passed']==all(gates[:2]) and result['all_ci_gates']==all(gates)
    return rows
def audit(finish,summary):
    validate()
    cfg=read(R/'release.json',RELEASE)
    assert cfg['training_criterion_met'] and not cfg['held'] and not cfg['ci'] and cfg['method']==TYPE
    check(E/'fields/entry.json',ENTRY)
    bound=read(E/'fields/bind-package.json',BIND)
    assert bound['decision']==RELEASE and bound['entry']==ENTRY
    end=read(Y/'complete.json',finish)
    begin=read(Y/'begin.json',end['begin'])
    assert end['decision']==begin['decision']==RELEASE and not end['independent']
    assert not end['network']and not end['training']and not end['held']
    assert end['roles']==begin['roles']==SCOPE and begin['entry']==ENTRY
    assert begin['binding']==BIND and begin['approval']==end['approval']
    owner=read(E/'owner.json',end['approval'])
    assert owner['authorized']and owner['one_pass'] and owner['roles']==SCOPE
    assert owner['decision']==RELEASE and owner['entry']==ENTRY and owner['binding']==BIND and not owner['held']
    assert owner['source']=='direct-user-reply'and owner['answer']=='Да, один запуск val, M7 и M8'
    assert cfg['zip_sha256']==bound['zip']==owner['zip']==begin['zip']
    assert moment(cfg)<=moment(bound)<moment(owner)<=moment(begin)<=moment(end)
    pack=read(T/'proof.json',summary)
    assert pack['proofs']['public_report']==finish and pack['proofs']['authorized']==SCOPE
    assert pack['proofs']['phases']==end['proofs'] and end['completed']==(not end['issues'])
    assert all(sha(T/k)==v for k,v in pack['files'].items())
    cursor=moment(begin)
    notes=[];reports={}
    for role in ['registry',*SCOPE]:
        if role not in end['proofs']:
            assert role in end['issues']
            continue
        stage=read(Y/(role+'-begin.json'))
        assert stage['approval']==end['approval']and stage['begin']==end['begin']and stage['entry']==ENTRY
        ok=(Y/(role+'-report.json')).is_file()
        receipt=read(Y/(role+('-report.json'if ok else'-failed.json')),end['proofs'][role])
        assert receipt['marker']==sha(Y/(role+'-begin.json')) and receipt['role']==role
        assert cursor<=moment(stage)<=moment(receipt)<=moment(end)
        cursor=moment(receipt)
        notes.append(dict(phase=role,start=stage['utc'],end=receipt['utc'],report=ok,successful=ok and role not in end['issues'],
                       marker=receipt['marker'],sha256=end['proofs'][role]))
        if ok:reports[role]=receipt['report']
    if 'registry'in reports:
        first=reports['registry']
        assert first['no_intersection']and(first['train'],first['core'],first['val'])==(2584,551,150)
        assert end['registry_calls']==1
    if 'val'in reports and not reports['val']['issues']:
        val=reports['val']
        assert val['official']and val['pairs']==150 and len(val['methods'])==2
        for lab in [TYPE,'rule53']:
            data=read(Y/('aggregate-'+lab+'.json'),val['methods'][lab]['aggregate'])
            assert data['summary']==val['methods'][lab]['summary']
            r=read(Y/('call-'+lab+'.json'),data['start'])
            assert r['calls']==150 and r['phase']=='val' and r['official']and r['name']==lab
            t=data['summary']['total']
            assert (t[0]+t[2],t[12]+t[14],t[13]+t[15],sum(t[16:20]),sum(t[20:24]))==(49,1519,3445,150,1374)
    artifacts={}
    if 'M7'in reports:
        a=reports['M7'];c=a['counts'];t=a['summary']
        assert end['reads']['fixture']==1 and c['passed']+c['failed']==c['rows']==a['target']==32
        assert a['passed']==(c['passed']==32) and a['missing']==32-c['passed']==c['failed']
        assert c['clean']==8 and 0<=c['clean_pass']<=8 and 0<=a['positive_pass']<=24
        assert c['passed']==c['clean_pass']+a['positive_pass'] and c['passed']<=min(c['schema'],c['semantic'])
        assert t['type_denominator']==t['total'][8] and a['account']['pairs']==32
        rows=[dict(passed=c['passed'],tested=32,missing=a['missing'],formal_pass=a['passed'],
                  schema_ok=c['schema'],semantic_ok=c['semantic'],clean_ok=c['clean_pass'],clean=8,
                  positive_ok=a['positive_pass'],positive=24,type_ok=t['type_correct'],type_denom=t['type_denominator'])]
        artifacts['M7.csv']=save(T/'M7.csv',table(rows))
    if 'M8'in reports:
        artifacts['M8.csv']=save(T/'M8.csv',table(steps(reports['M8'])))
    artifacts['operations.csv']=save(T/'operations.csv',table(notes))
    result=dict(script=sha(Path(__file__).resolve()),release=RELEASE,entry=ENTRY,bound=BIND,approval=end['approval'],
        start=end['begin'],finish=finish,summary=summary,phases=end['proofs'],issues=end['issues'],artifacts=artifacts,
        independent=False,one_run=True,protected=False)
    print('Public audit',save(T/'audit.json',encoded(result)+b'\n'),len(notes),list(artifacts))
if __name__=='__main__':audit(*sys.argv[1:])
