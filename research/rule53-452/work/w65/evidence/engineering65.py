"""Verify engineering evidence without any reruns. Only signed receipts, aggregates and application bytes."""
from evidence65 import *
MAP={"word":"utility/complete.json","context":"utility/context/complete.json","diag":"functional/result.json","wide":"broad/run-release01/complete.json","windows":"regression/windows-release01/complete.json","feat310":"featureaudit/verified-i9a-3.10.11-335b194cdf20fbff.json","feat312":"featureaudit/verified-i9a-3.12.14-335b194cdf20fbff.json","mx310":"mixcheck/post-310.json","mx312":"mixcheck/post-312.json","diagready":"functional/path/ready.json"}
PINS={"word":"0f08097186c1c6e0506afd3373f279d992a9f456bf40bb27afb283261e65c9d8","context":"6864ccfede3d96069e56dd90c5a2caa20afe56d62da7ab607a9d2d11d986b40b","wide":"a046b0b34fb57fc496fefc7ee6f0287f734bf316b2b45e244038bdc6176789a5","windows":"6373d1fa2c6ad4e6fc965ee8fa75fb5329033e54e4a8427da0e07839da292f73","mx310":"eb70c15feed6261fa1f4dd9ac32ccd2960c0b381c956278a7489c7c46d451a89","mx312":"0320264b0c4bcd4b8da0a2b6a4b9df5cfde00ef93227e0b398f9e278f801a1b2","feat310":"5fd1525904100e30c06d06e32ee5af621e2341f0eb777c468e445f5e961e3911","feat312":"03dca3ea156cf22579128b5b6e8c3f4e8bb284a131d89a40178c02f1357d6189","diag":"0ec3bea682f70e1b89a156889b50dc81c2a237a1f5330e8c038be3fbd93291ec","diagready":"4b9df7a1d5ede60e192242442111551413b1a32857e6e68b407abcf366086286"}
RELEASE='95b6080961caad666d487240e011f6dfdc00403e4f90e986f130b6f9482f64bd'
OUT=O/'engineering'
def auc(rows):
    for row in rows:
        w,t,l=map(int,(row['wins'],row['ties'],row['losses']))
        assert min(w,t,l)>=0
        n=w+t+l
        if 'comparisons'in row:
            assert int(row['comparisons'])==n==42140 and int(row['pairs'])==61
        else:
            assert n==int(row['positive'])*int(row['negative'])
        assert Q(w*2+t,n*2)==Q(row['auc'])
def utility(s,w):
    assert w['train_only'] and s['train_only'] and not s['decision'] and not s['data_saved'] and w['no_changes']
    assert w['tokens_per_scheme']==20836 and w['channels_checked']==2*2*20836*5
    assert s['counts']==[551,533,20836,7498]and s['source']['train']==w['bindings']['train']
    assert w['bindings']['fixed']==s['source']['release']==RELEASE and w['bindings']['schemes']==s['source']['folds']
    assert all(x['fold_intersections']==0 and sum(x['sizes'])==551 for x in s['source']['folds'].values())
    result=[]
    for k,p,m,n in [('public',O/'utility',s['files'],55),('context',O/'utility/context',w['hashes'],60)]:
        st,wt=[list(csv.DictReader(check(p/key,m[key]).read_text(encoding='utf-8-sig').splitlines()))for key in ('stats.csv','within.csv')]
        assert len(st)==n and len(wt)==(10 if k=='context'else 5)
        auc(st);auc(wt)
        for row in wt:
            feature=row['feature']
            scheme=row.get('scheme','all')
            [main]=[x for x in st if x['feature']==feature and x['scheme']==scheme and x['fold']=='micro']
            assert int(main['pairs'])==551 and int(main['positive'])==7498 and int(main['negative'])==13338
            assert main['direction']==row['direction']
            result.append(dict(kind=k,scheme=scheme,feature=feature,direction=main['direction'],pairs=main['pairs'],
                          positive=main['positive'],negative=main['negative'],all_auc=main['auc'],within_pairs=row['pairs'],
                          within_comparisons=row['comparisons'],within_auc=row['auc']))
    return result
def diag(s,b,zipsha):
    assert b['started']==False and b['calls']==0 and b['inventory']==136 and b['rejected']==15 and b['zip']==zipsha
    for path,pin in b['files'].items():check(U/'functional'/path,pin)
    assert s['decision_sha256']==RELEASE and s['zip_sha256']==zipsha and s['status']=='diagnostic_complete'
    assert s['calls_per_interpreter']==s['abi']['comparisons']==128 and s['contrasts']==64 and s['reference_spans']==72
    assert s['abi']['equal_fields'] and s['abi']['mean_max_abs']<=s['abi']['mean_tolerance']and not s['contractual_acceptance']
    assert s['child_stderr_empty']and s['child_exit_zero'] and s['synthetic']
    m=read(U/'functional/start.json',s['start'])
    assert m['one_shot']and m['decision_sha256']==RELEASE and m['manifest_sha256']==b['files']['frozen.json']
    assert datetime.datetime.fromisoformat(m['utc'])>datetime.datetime.fromisoformat(b['utc'])
    a=s['aggregates'];rows=[]
    for level in ('fragments','answers'):
        t=a[level]
        tp,fp,fn,tn=[t[key]for key in ('TP','FP','FN','TN')]
        assert Q(t['f1'])==Q(2*tp,2*tp+fp+fn)
        assert Q(t['precision'])==Q(tp,tp+fp) and Q(t['recall'])==Q(tp,tp+fn)
        if level=='answers':
            assert Q(t['fpr'])==Q(fp,fp+tn) and fp+tn==tp+fn==64
        else:assert tp+fn==72 and tn is None and t['fpr']is None
        rows.append(dict(part=level,TP=tp,FP=fp,FN=fn,TN=tn,precision=t['precision'],recall=t['recall'],F1=t['f1'],FPR=t['fpr']))
    assert a['answers']['TN']==a['clean']['correct']
    assert a['strict']['correct']==a['positive']['correct']+a['clean']['correct']
    assert a['type_given_match']['total']==a['fragments']['TP']
    for key in set(a)-{'fragments','answers'}:
        v=a[key];assert Q(v['correct'],v['total'])==Q(v['value'])
    return rows
def check_wide(w):
    d=U/'broad/run-release01'
    assert w['release_checked']and w['purpose']=='candidate' and w['passed']
    assert all(sha(d/k)==v for k,v in w['inventory'].items())
    v=w['rows'];c=w['counts'];assert len(v)==12
    assert len({(x['version'],x['order'])for x in v})==12 and len({x['version']for x in v})==6
    for k in ('completed','passed','checked','exact','errors_ok','tapes_equal'):
        assert c[k]==sum(int(x[k]) for x in v)
    assert all(x['passed']and x['exit_code']==0 and x['checked']==x['exact']==x['tapes_equal']==24 and x['errors_ok']==8 for x in v)
    return [{k:x[k]for k in ('version','order','checked','exact','errors_ok','tapes_equal','passed','exit_code','features','max_mean_error')}for x in v]
def extra(data,zipsha):
    fl=[];mixes=[]
    for k in ('310','312'):
        r=data['feat'+k];c=r['comparison']
        assert r['status']=='PASS' and r['zip_sha256']==zipsha
        assert len(c['feature_order'])==5 and sum(c['comparisons_by_port'].values())*5==c['scalar_comparisons']
        m=max(max(x)for x in c['max_abs_by_port'].values());assert m<=c['absolute_tolerance']
        fl.append(dict(abi=k,pairs=c['synthetic_pairs'],tokens=c['totals']['token_count'],scalars=c['scalar_comparisons'],
                 max_abs=m,tolerance=c['absolute_tolerance'],proof=PINS['feat'+k]))
        m=data['mx'+k];x=m['results']
        assert m['product']['archive_sha256']==zipsha and not m['official_m8'] and x['calls']==330
        assert m['result_sha256']==data['mx310']['result_sha256']and x==data['mx310']['results']
        for name,y in x['metrics']['mechanical'].items():
            t=y['total'];assert t['n']==sum(q['n']for q in y['steps'].values())
            assert Q(t['max_error'])==max(Q(q['max_error'])for q in y['steps'].values())
            assert t['within']==(Q(t['max_error'])<=Q(3,20))
            mixes.append(dict(abi=k,test=name,n=t['n'],max_error=t['max_error'],threshold='3/20',passed=t['within'],official_M8=False))
    return fl,mixes
def main():
    validate()
    r=read(U/'qualification/release.json',RELEASE)
    data={k:read(U/path,PINS[k]) for k,path in MAP.items()}
    z=r['zip_sha256']
    util=utility(data['word'],data['context'])
    wide=check_wide(data['wide'])
    synthetic=diag(data['diag'],data['diagready'],z)
    fl,mixes=extra(data,z)
    files={}
    for n,rows in [('features',fl),('influence',util),('abi',wide),('mixes',mixes),('diagnostic',synthetic)]:
        leaf=n+'.csv';files[leaf]=save(OUT/leaf,table(rows))
    report=dict(qualified=RELEASE,zip=z,script=sha(Path(__file__)),sources={MAP[k]:v for k,v in PINS.items()},files=files,
        D65=data['diag']['aggregates'],broad=data['wide']['counts'],official=False,extra_preflight=PINS['diagready'])
    print('Technical',save(OUT/'proof.json',encoded(report)+b'\n'),len(files),len(util))
if __name__=='__main__':main()
