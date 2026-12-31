"""Existing synthetic counterfactual regression. Never a selection or acceptance instrument."""
from qpaths64 import *
import pairgen63 as gen, paircalc63 as old, all64, csv
HERE=D/'supplement'
KIT=Path(os.environ['KIT63'])/'tables'
REFERENCES={'metrics':'64dfd8a9c50b24f0537eb1f4b1619c0f265ed8e8f4a6e3809e25bd9bdd333a59',
 'pairs':'c91d8878d2faca5417996580d30c12e66fa58b3f6722e5ee31b893cede5a08ac',
 'changes':'174750180a565c1189749016234f4d7bc7cf862a03543a4ada0fdaf8e5517731'}
def fixed():
    known={'pairgen63':'e603c5bbc2072528fa7ad643fd4e97ba6dfbf8f965cdea6e585611ce82602bcf',
         'paircalc63':'2119341810397b2008ea34b941a4ef442d3cfdddcc1325261f7a835ab4fa1091',
         'pathproof63':'dfee70af190d0b2117a3029280adf34f3433d2997e999ceb136d5bd410e2785e',
         'proofkit63':'d440d3d4a935ac41064384d624e6ddea78d321dcc187583e0b5c470694f04ba8',
         'funcworker63':'3a2d1df6dda8016fdae06b8169e2099b420de7917e217da64a9fb6bdf060f63d'}
    expected={V/'code'/(name+'.py'):h for name,h in known.items()}
    expected.update({KIT/('contrast-'+k+'.csv'):h for k,h in REFERENCES.items()})
    expected.update({HERE/'plan.md':'55e6a6423c06414d30b12b804479079e5a440b0aec2eaee6bd7beaaa07430789'})
    assert sha(HERE/'plan.md')==read(HERE/'registration.json')['plan']
    for p,h in expected.items():assert sha(safe_file(p))==h
    for p in [V/'code/exact63.py',V/'code/gridtables63.py',V/'code/funcbase63.py',V/'code/recount63.py',HERE/'registration.json',D/'qpaths64.py',Path(__file__)]:
        expected[p]=sha(safe_file(p))
    return {p.relative_to(BASE).as_posix():v for p,v in expected.items()}
def past():
    def load(k,n):
        with (KIT/('contrast-'+k+'.csv')).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        assert len(rows)==n*5 and collections.Counter(r['model'] for r in rows)=={k:n for k in old.NAMES}
        return rows
    out={}
    metrics=load('metrics',486);pairs=load('pairs',81);changes=load('changes',7)
    for m in old.NAMES:
        base=dict()
        for r in pairs:
            if r['model']!=m:continue
            n=int(r['n'])
            a={k:int(v) for k,v in r.items() if k not in ('model','kind','form','n')}
            assert a['contrasts']==n//2==sum(a[k] for k in ('correct','reverse','both','neither'))
            assert 0<=a['strict']<=a['correct'] and 0<=a['both_strict']<=a['both_orientations']<=a['squares']==n//4
            block=[x for x in metrics if all(x[k]==r[k] for k in ('model','kind','form','n'))]
            assert len(block)==6
            vals=[int(x[k] or 0) for x in block for k in ('TP','FP','FN','TN')]+[int(block[-1]['outside'])]
            assert old.check_totals(vals,n)
            assert list(csvdicts(old.longrows({k:r[k] for k in ('model','kind','form','n')},vals)))==block
            assert vals[16]==a['correct']+a['both'] and vals[17]==a['reverse']+a['both']
            if r['kind']==r['form']=='all':base=dict(pairs=a,total=vals)
        assert base
        for r in changes:
            if r['model']==m:
                assert int(r['lost'])+int(r['gained'])==int(r['changed'])==192-int(r['both_right'])-int(r['both_wrong'])
        out[m]=base
    return out
def csvdicts(rows):
    for q in rows:
        yield {k:str(v) if v is not None else '' for k,v in q.items()}
def compute(rows,preds,name):
    raw=audit.matrix(rows,preds)
    acc=[];record=[];pairs=[]
    for g,f,ix in old.subsets(rows):
        values=list(map(int,audit.total([raw[i] for i in ix])))
        report=evaluate([rows[i] for i in ix],[preds[i] for i in ix])
        assert values==list(total25(report)) and old.check_totals(values,len(ix))
        audit.verify_levels(report,values)
        result=old.break_down(rows,raw,ix)
        assert values[16]==result['correct']+result['both'] and values[17]==result['reverse']+result['both']
        meta=dict(model=name,kind=g,form=f,n=len(ix))
        pairs.append(dict(meta,**result))
        record.extend(old.longrows(meta,values))
        acc.append(dict(meta,values=values,squares=result))
    assert len(acc)==81 and len(record)==486
    for s in [acc[1:9],acc[9:17],acc[17:]]:
        assert list(audit.total([i['values'] for i in s]))==acc[0]['values']
        assert all(sum(x['squares'][n] for x in s)==total for n,total in acc[0]['squares'].items())
    transitions=list(old.transitions(rows,raw,name))
    assert len(transitions)==7
    return dict(metrics=record,pairs=pairs,changes=transitions),acc
def rehearsal():
    pins=fixed()
    rows=gen.cases();meta=gen.audit(rows)
    history=past()
    tables,items=compute(rows,[r['spans'] for r in rows],'ideal')
    top=items[0]['squares']
    assert top['correct']==top['strict']==768 and top['both_orientations']==top['both_strict']==384
    assert all(row['changed']==row['both_wrong']==0 for row in tables['changes'])
    assert fixed()==pins
    print(len(items),meta,top,history['Q'],len(pins))
def confirm(file,h):
    cfg=qualified(file,h)
    item=cfg['products'][0];tag=item['name']
    pins=fixed()
    assert all(cfg['pinned'][k]==v for k,v in pins.items())
    base=HERE/'contrast'
    marker=begin_once(base/'start.json',dict(release=h,files=pins,primary=tag,mode='synthetic-regression'))
    history=past()
    rows=gen.cases();meta=gen.audit(rows)
    assert len(rows)==1536
    run=run_process(D/item['folder'],tag,'complete',run_rows(rows))
    assert run['version']=='0.4.1' and run['python']=='3.10.11' and run['count']==1536
    headline,mat=counters(rows,run['records'],tag)
    tables,items=compute(rows,[r['spans'] for r in run['records']],tag)
    assert headline['total']==items[0]['values']
    files={k:all64.export(base/('contrast-'+k+'.csv'),t) for k,t in tables.items()}
    assert all(sha(base/('contrast-'+k+'.csv'))==v for k,v in files.items())
    assert qualified(file,h)==cfg and pins==fixed()
    dest=base/'complete.json'
    lock(dest,dict(utc=now(),start=marker,release=h,baseline=history,generator=meta,synthetic_only=True,
       model=tag,zip=item['zip_sha256'],headline=headline,views=items,csv=files,transitions=tables['changes']))
    print('Artificial only',tag,sha(dest),headline['total'],items[0]['squares'])
if __name__=='__main__':
    if sys.argv[1:]==['dry']:rehearsal()
    else:
        assert len(sys.argv)==4 and sys.argv[1]=='confirm'
        confirm(Path(sys.argv[2]),sys.argv[3])
