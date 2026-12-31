"""Additional F41 provenance. Remain on the approved training core only."""
from qpaths64 import *
import qfold38,qfold39
PINS={
 "edits41/adjust.py": "d1913ae9688bd6f5f4821f284d190b312e282e9bac7aa7f269235d79969c62b8",
 "edits41/admit.py": "ff732d5175a10f4f787a77d305a15b083fe42d90cd2ecd211489be3a177ccbd9",
 "edits41/admit2.py": "74fe1a9c1ec3028afafee68ad85878c33f8a83e2b9a85e9c7f2a16285be6db56",
 "edits41/all37-complete.json": "8ce21670be0717b818505c265117130d6f8a8ac38e78dccb3dd47e7793aa7ae4",
 "edits41/all37-start.json": "76b940e7f662577f0c01080d5b02b0b3ecd16ea02298bc3e2a900bfb07cc7855",
 "edits41/edcheck.py": "f7fe377d49339b95c54de35ec46f6f96a29b954f1cdfa284d1181d8cd50c2e48",
 "edits41/edcheck2.py": "ea330ad655a8571f36acc9f7e672845e1cc12cd5131c556328fc12134cd45b58",
 "edits41/notice2.md": "b7769b97c43930d93d19c5e65dae5a63df537d981a105d986c6a01cc972224ce",
 "edits41/plan.md": "6228e6b760a3284becb92d6deb83f60c78dc6ab294ffd11a5153d9848d31bb87",
 "edits41/registration.json": "a89bb2ca609c97057a744068a060f2dd63dcbc790d302afecc64109ae3a72007",
 "edits41/test-failure.json": "f949fd93a15605dc836535807bab7929cc2119d7e223af1f6815b208a38d86e3",
 "edits41/test-start.json": "bb71b6736a1cd5f685a8afa52844f3b3ab44cd2bc303283414bd2fef1e9dd5f2",
 "edits41/test2-start.json": "299411cd13cdfdc1e952ca278bcae8ce17d5f5898aee4c1de61bef75427faf45",
 "edits41/tested2.json": "cf094a40f2e13249e4898d08f599a395b1b7d0a57300823c3184f2fc57a10ee5",
 "qualification/qfold38.py": "7d822466ac02ff055736d7a911ef28bd298aab0accb516ab0d874e1f0393d736",
 "qualification/port38/projections.json": "a3fa2144ba17e7e9b475fb2bab66c7538cf194d522ea19699b3b576dce6154b5",
 "qualification/qfold39.py": "ecb7fcfd7b443fb67745103d5c42508fdf0ed0a2c5c787629aa362569ebac006",
 "qualification/port39/projections.json": "9576f225ebd5683b00b7037e09bffd69c6e1479b45b7093ac791740731850ccb",
 "qualification/qchild64.py": "216ad369c1bcdc15aaee43bc4db091dc2e2abe66879e1df267404de7568fba74",
 "qualification/qpaths64.py": "cf867a5185a3b086a4c83f1c6491f5607e9313fca7409f7526529eae2ce97114",
 "runtime/light38/failure-diagnosis.json": "8800deb84b67c36c93acc8315313403de69d1b3b12db283d8fdb815b0280f626",
 "qualification/port41/plan.md": "922c1bbbc04abaa0dd3f3992fedb56172502b768d24dbe4990595832a717cee3",
 "qualification/port41/registration.json": "d58f5c31882552d97133853be350806efe74a954938355092d2c2230f38149aa",
 "runtime/light41/plan.md": "ee5738bd44c0b5f038e657409a21bac856a6ed014d7c53b6308c70334c8d9427",
 "xgi/projection-complete.json": "fbb9a41ec484f68e6aaf5d6170fd16611c77858f73e892e9ea85678bc67f2a6b",
 "qualification/portable/techgj01/complete.json": "8e340d325dc2f1dc66ffd03dbb1618734605234df2a3296912f5711e6cc57b35",
 "runtime/light41/first/L41/product/XGJ-799/L41/standard/receipt.json": "363ef8df03a00ec8ac553f522703a6c2a127095659c1b8c928ceddf349c6ab05",
 "qualification/portable/techgi01/complete.json": "3480cfd2174a6d97abf2c21330df2efb81359db0619a0c4301dc7b7b9e7b3443"
}
PREV={
 "XGJ-799": [
  "techgj01",
  "F:/Smarty_Chumkov_work/work/w64/runtime/light38/first/L38/product/XGJ-799/L38/standard/spanver-0.4.1.zip",
  "d27fe4c092db51601f48ddc1f2de644d196ebb043ffaf40d0740721f796bde6c"
 ],
 "XGI-4215": [
  "techgi01",
  "F:/Smarty_Chumkov_work/work/w64/runtime/light39/first/L39/product/XGI-4215/L39/standard/spanver-0.4.1.zip",
  "50fe9703cf1ad9c74d0469f6a286488cd62af1256754fa9ac25d92c30d55392d"
 ]
}
HOOK=W/'edits41'
def status():
    assert __debug__ and Path(__file__).resolve()==D/'qfold41.py'
    for n,h in PINS.items():assert sha(safe_file(W/n))==h,n
    for n in ('test2-start','all37-start'):
        v=read(HOOK/(n+'.json'))['files']
        for p,h in v.items():assert sha(safe_file(W/p))==h,p
    c=read(HOOK/'all37-complete.json')
    assert c['signals']==c['changed']==c['changed_legacy']==0 and c['admissible']
    assert c['rows']==551 and c['decisions']==1060124
    assert c['code']==sha(HOOK/'adjust.py') and c['start']==sha(HOOK/'all37-start.json')
    assert read(HOOK/'tested2.json')['start']==sha(HOOK/'test2-start.json')
    x=read(W/'xgi/projection-complete.json')
    assert x['matched_per_python']==2204 and x['features_per_python']==416720 and x['same_coordinates'] and x['same_five_features']
    for k,h in x['checks'].items():assert sha(W/'xgi'/('projection-check-'+k+'.json'))==h
    return sha(Path(__file__))
def lineage(parent,name,path,h):
    oldtag,op,oh=PREV[name]
    prior=D/'portable'/oldtag
    new,model,summary=envelope(safe_file(Path(path)),h)
    prev,was,source=envelope(safe_file(Path(op)),oh)
    reference=read(prior/'complete.json')
    assert jbytes(reference['model'])==jbytes(source)
    assert summary['name'] in ('TECH-'+name,name)
    assert summary['entries']==source['entries']==86 and summary['bytes']<=600000
    for k in ('calibration','long','plugin_model','recipe','short','theta'):
        assert summary[k]==source[k],k
    assert jbytes(model['model'])==jbytes(was['model'])
    assert summary['product']!=source['product']
    assert b'_many' in new['spanver/product.py'] or b'_many' in new.get('spanver/plugin64.py',b'')
    tech=summary['name'].startswith('TECH-')
    if tech:
        assert jbytes(was)==jbytes(model)
        assert set(prev)==set(new)
    live=Path(path).parent/'receipt.json'
    assert safe_file(live)
    ins=dict(files=PINS,script=sha(Path(__file__)),receipt=sha(live),relative=Path(path).relative_to(BASE).as_posix(),
        zip_sha256=h,name=name,before=sha(prior/'complete.json'),old_tag=oldtag,tech=tech,previous=oh,model=summary,
        different=sorted(k for k in set(prev)|set(new) if prev.get(k)!=new.get(k)))
    return ins,prior,reference
def same(dest,tech,prior,reference):
    b=read(dest/'complete.json')
    for k in ('n_calls_per_runtime','features_per_runtime','tokens_per_runtime','source_sha','source_model','full_fit_not_loaded','train_only','rehearsal'):
        assert b[k]==reference[k],k
    assert b['n_calls_per_runtime']==2204 and b['tokens_per_runtime']==83344 and b['features_per_runtime']==416720
    assert b['full_fit_not_loaded'] and b['train_only'] and not b['rehearsal']
    assert set(b['configs'])==set(reference['configs']) and len(b['configs'])==10
    for k,u in b['configs'].items():
        v=reference['configs'][k]
        assert all(u[p]==v[p] for p in ('engine','fit','n','omitted','sha','theta'))
        if tech:assert u==v
    assert sorted(b['reports'])==['3.10.11','3.12.14'] and len(set(b['reports'].values()))==1
    for v,h in b['reports'].items():
        report=v+'.json'
        assert sha(dest/report)==h and sha(prior/report)==reference['reports'][v]
        if tech:assert h==reference['reports'][v]
        x=read(dest/report);y=read(prior/report)
        assert set(x)==set(y)=={'v7.C','v7.T','gkf.C','gkf.T'}
        for panel,a in x.items():
            assert all(a[k]==y[panel][k] for k in ('coord_sha','vector_hash','folds','total','metrics','levels','observations','pairs','spans','tokens')),panel
    return b
def main(args):
    status()
    if args==['check']:
        print('Preflight',len(PINS),'F41');return
    mode,tag,name,p,h=args
    assert mode in ('full','resume_report') and re.fullmatch('[a-z0-9-]+',tag)
    dispatch={'XGJ-799':qfold38,'XGI-4215':qfold39}[name]
    path=Path(p)
    assert name in dispatch.RECIPES
    doc,prior,old=lineage(dispatch,name,path,h)
    dest=D/'portable'/tag
    start=D/'port41'/(tag+'-start.json')
    done=D/'port41'/(tag+'-complete.json')
    if mode=='full':
        assert not dest.exists() and not start.exists()
        begin_once(start,doc)
        dispatch.run(tag,name,path,h,dry=False)
    else:
        assert (dest/'complete.json').is_file() and start.is_file() and not done.exists()
    original=read(start)
    for k in doc:assert jbytes(original[k])==jbytes(doc[k]),k
    ready=same(dest,doc['tech'],prior,old)
    assert jbytes(ready['model'])==jbytes(doc['model'])
    assert sha(path)==h and status()==doc['script']
    print('F41 verified',tag,write_json(done,dict(begin=sha(start),before=doc['before'],after=sha(dest/'complete.json'),
        equal_weights=True,equal_counters=True,technical=doc['tech'],models=len(ready['configs']),zip=h,source=ready['source_sha'],
        features=ready['features_per_runtime'],calls=ready['n_calls_per_runtime'],reports=ready['reports'],train_only=True)))
if __name__=='__main__':main(sys.argv[1:])
