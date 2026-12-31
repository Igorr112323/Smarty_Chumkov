"""Verify exact selection, admissions and open-train provenance without opening evaluation sets."""
from pathlib import Path
import hashlib,json,sys,os,re,collections
D=Path(__file__).resolve().parent;W=D.parent;P=W/'review/exact';BASE=W.parents[1]
assert __debug__ and W==Path(os.environ['WORK64']) and W.drive=='F:' and D==W/'qualification'
def h(file):return hashlib.sha256(file.read_bytes()).hexdigest()
def read(path):return json.loads(path.read_bytes())
def include(pins,path,key=None):
    assert W in path.parents and path==path.resolve(strict=True) and not path.is_symlink()
    name=path.relative_to(BASE).as_posix()
    assert not re.search(r'(?i)held351|test301|semantic_acceptance\.json|/(?:val|holdout|test)/|\.(?:jsonl|parquet)$',name)
    if name not in pins:pins[name]=h(path)
    if key is not None:assert key==pins[name],name
    return pins[name]
def get(pins,path,key=None):
    include(pins,path,key)
    return read(path)
def fixed(pins):
    for fn in ['plan.md','registration.json','data64.py','flow64.py','review/plan.md','qualification/plan.md','review/exact/replay.py','review/exact/plan.md','review/exact/registration.json',
             'review/CONTINUE-301607.md','review/github-301409.json','review/complement/complete.json','review/decompose/complete.json','xt/CHECKPOINT.json','xtb/repair.json',
             'edits/plan.md','edits/admit.py','edits/registration.json','edits/edcheck.py','edits/test-start.json','edits41/plan.md','edits41/registration.json','edits41/notice2.md',
             'edits41/admit.py','edits41/admit2.py','edits41/edcheck.py','edits41/edcheck2.py','edits41/test2-start.json','edits41/test-start.json','edits41/test-failure.json']:
        include(pins,W/fn)
    include(pins,Path(__file__).resolve())
    status=get(pins,W/'review/status-301608.json','8c9a3f6b0492a5dab583196ca2f0b6fd2299b98e7d4e3723c63b376099a94588')
    assert status['same'] and status['head']==read(W/'registration.json')['base'] and status['n']==608
    assert status['tree']=='3d8bc45f712bf4621c6c3d36d3bef37f875decce3dada741354d79db86ba75e2'
    for f,d in status['evaluation'].items():assert h(W.parent/'repo'/f)==d
    for area in ['calibration','clientsnext']:
        a=W/area
        manifest=get(pins,a/('code.json' if area=='calibration' else 'manifest.json'))
        for f,d in manifest['scripts'].items():include(pins,a/f,d)
    for doc in ['calibration/HANDOFF.md','clientsnext/HANDOFF.md','posix/posix64.py','posix/check.py','posix/pin.json','posix/plan.md','posix/registration.json','posix/message.py']:
        include(pins,W/doc)
def exact(pins,families,extensions):
    seed=get(pins,P/'summary41.json','4fd30e2567c09bb0fcdbc769818c8dce850205c5488c14f2e06eb036b7f1a6ea')
    assert not seed['observations_read'] and seed['selection_reproduced']
    for k,v in seed['pins'].items():include(pins,W/k,v)
    table=dict(seed['by_group'])
    for code in extensions:
        assert re.fullmatch('set[0-9]{2}[a-z]?',code)
        folder=P/code
        records=get(pins,folder/'complete.json')
        init=get(pins,folder/'start.json',records['start'])
        for k,v in init['pins'].items():include(pins,W/k,v)
        assert not records['observations_read'] and records['train_grid_only'] and not records['differences']
        assert set(init['groups'])==set(records['answers'])==set(records['summary'])
        check=collections.Counter()
        for fam,sig in records['answers'].items():
            assert fam not in table
            report=get(pins,folder/(fam+'.json'),sig)
            assert report['group']==fam and report['start']==records['start'] and not report['discrepancies']
            info=records['summary'][fam]
            assert all(report[k]==v for k,v in info.items() if k!='discrepancies') and info['discrepancies']==0
            groups={policy:it['index'] for policy,it in report['both'].items()}
            within={policy:{s:[k[policy]['index'] for k in seq] for s,seq in report['fold'].items()} for policy in ('M','S')}
            lock=get(pins,W/fam/'lock.json')
            assert lock['nested']==within and groups==lock['chosen']
            table[fam]=dict(source=code,chosen=groups,methods=info,sha256=sig)
            check.update(info)
        assert dict(check)==records['totals']
    assert set(families)==set(table),(set(families)^set(table))
    total=collections.Counter()
    for fam,summary in table.items():
        lock=get(pins,W/fam/'lock.json',families[fam]['selection'])
        assert summary['chosen']==lock['chosen']==families[fam]['choices']
        assert summary['methods']['examined']==24 and summary['methods']['discrepancies']==0
        assert len(read(W/fam/'menu.json')['menu'])==summary['methods']['alternatives']
        include(pins,W/fam/'menu.json')
        include(pins,P/summary['source']/(fam+'.json'),summary['sha256'])
        total.update(summary['methods'])
    assert total['examined']==24*len(families) and not total['discrepancies']
    return dict(total)
def checks(pins,families,area,counts):
    seen={};totals=collections.Counter()
    folder=W/area
    code=include(pins,folder/'adjust.py')
    test=include(pins,folder/('tested.json' if area=='edits' else 'tested2.json'))
    for p in sorted(folder.glob('*-complete.json')):
        rec=read(p)
        init=folder/p.name.replace('-complete.json','-start.json')
        assert h(init)==rec['start']
        entry=read(init)
        group={f.split('/')[0] for f in entry['files'] if f.endswith('/complete.json')}
        assert group
        if not (group&set(families)):continue
        assert group<=set(families) and not group&set(seen)
        if area=='edits41':assert set(rec['families'])==group
        assert rec['admissible'] and rec['rows']==551 and rec['protocol_version']=='1.0.0'
        assert all(not rec[k] for k in ('held','val','semantic'))
        assert rec['changed']==rec['signals']==rec.get('changed_legacy',0)==0
        assert entry['tested']==test and rec['code']==code
        assert sum(counts[f] for f in group)==rec['decisions']
        for rel,d in entry['files'].items():include(pins,W/rel,d)
        include(pins,init)
        stamp=include(pins,p)
        seen.update({f:dict(batch=p.name,sha256=stamp) for f in group})
        totals.update({k:rec[k] for k in ('decisions','nonempty','changed','signals')})
    assert set(seen)==set(families),(area,set(seen)^set(families))
    return dict(receipts=seen,total=dict(totals),code=code,tests=test)
def collect(pins,tag,extensions):
    assert re.fullmatch('round[0-9]+[a-z]?',tag)
    fixed(pins)
    order=get(pins,W/'review/standings'/tag/'order.json')
    fam={k.lower():v for k,v in order['families'].items()}
    assert 'xt' not in fam and 'xtb' in fam and 'xh' in fam
    results=exact(pins,fam,extensions)
    counts={}
    for f,cfg in fam.items():
        d=W/f
        for fkey,n in [('registration.json','registration'),('plan.md','plan'),('training.json','training'),('start.json','start'),('complete.json','receipt')]:include(pins,d/fkey,cfg[n])
        r=get(pins,d/'results.json',cfg['results'])
        assert r['lock']==cfg['selection']
        records=get(pins,d/'local/coords.json',r['local_coords'])
        assert set(records)==set(r['metrics'])=={'v7.C','v7.T','gkf.C','gkf.T'}
        assert all(set(seq)==set(r['metrics'][s]) for s,seq in records.items())
        counts[f]=sum(len(rows) for sub in records.values() for rows in sub.values())
        assert all(len(rows)==551 for sub in records.values() for rows in sub.values())
        if cfg['diagnostic']:assert f=='xh'
        else:assert counts[f]==cfg['matched_per_version'],f
    legacy=checks(pins,fam,'edits',counts)
    revised=checks(pins,fam,'edits41',counts)
    assert legacy['total']==revised['total']
    return dict(quality_selection=results,edits=legacy,edits41=revised,counts=counts,per_abi=sum(n for f,n in counts.items() if f!='xh'),
                family_count=len(fam),diagnostic='xh',train_only=True,no_confirmation=True)
def main():
    assert sys.argv[1]=='test'
    items={};obj=collect(items,sys.argv[2],sys.argv[3:])
    for name,z in items.items():assert h(BASE/name)==z
    print('Reference pins verified',len(items),obj['family_count'],obj['quality_selection'],obj['edits41']['total'],obj['per_abi'])
if __name__=='__main__':main()
