"""Isolated synthetic integration checks, with original counters and SHA carried over from L47."""
from pathlib import Path
import json,hashlib,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import build48b as g,validate48b as verify,stage48
from build48b import b,e,s,MODE,audit
from limits48 import HOME
PINS={
'light48/build48b.py':'d850f3eb721d9f0af809da1bd491ed3c1df4250d225051c81bfe11dccc8ecbe3',
'light48/trace48a.py':'b5dacfc06b9cfa54036ee4cd7677592cca0d1a5570efc6dbaf1a37e187fb7d70',
'light48/testv26.py':'5f80ab5e865b0507a58f2cd930ba3da55a67ad60fa3e6b72467649908bb2674c',
'light47/audit-main/summary.json':'7e510edee330ed096c23b3b29bb3f48ecfb796b3bf540f40e4504c22d401cf33',
'light47/edges/edge.json':'f39560fe58d2a7388c9c3b95952bcfebd53886ccf8858db1842d12896cfbf201',
'light48/preflight/third/result.json':'b0b3c203b64bfbfc9a3b56a4b07f4346015ed44a0081a51de7a421fa0f3aabdf',
'light48/stage48.py':'5406493fd10f74d92427a19c91fbd55a716b5493c74602eee97846ca08ba0792'}
TECH='4dd06789826589154026d7dd7d7dcbd44923a54f3eb9f094e2917a8319d165c5'
RECEIPT='467e18cee5c9009f27b53ece0d44288a6b810ddc8f4adef13202772a2a1a299d'
CHOSEN='4e3e5bc403f63202692b3f8d10f4db94de7c380d5283f00b9dd7377f25a27bb1'
ROOT=HERE/'second/L48'
def reference(path):return json.loads(e.pin(HOME/path,PINS[path]))
def checked(record,prior):
    assert record['mode']==MODE and prior['mode']=='L47'
    same=dict(record,mode='L47')
    differing=[k for k in set(prior)|set(same)if same.get(k)!=prior.get(k)]
    assert not differing,differing
    assert b.receipt(same)==b.receipt(prior)
def execute(tag):
    usage=s.task_limits()
    assert __debug__ and tag.isalnum()
    out=HERE/tag
    assert not out.exists()
    g.check()
    for path,k in PINS.items():e.pin(HOME/path,k)
    siblings=stage48.support()
    for file,body in siblings.items():assert b.read(HERE/file)==body
    import cli48 as cli,envelope48
    selected=json.loads(e.pin(ROOT/'selected.json',CHOSEN))
    area=ROOT/g.PREFIX
    assert (HERE/selected['path'])==area and selected['sha256']==TECH and selected['receipt']==RECEIPT
    assert selected['shell']['files_ok']==86 and selected['shell']['success']
    meta=json.loads(e.pin(area/'receipt.json',RECEIPT))
    assert verify.validate(area,TECH)==meta
    prior=reference('light47/audit-main/summary.json')['report']['L47']
    old_edge=reference('light47/edges/edge.json')['jobs']['L47']
    init=reference('light48/preflight/third/result.json')['reports']
    files,cfg,info=envelope48.envelope(area/b.PACKED,TECH)
    assert (info['entries'],info['bytes'])==(86,594584) and cfg['name']=='TECH-XGP-196'
    assert info['model_decoded']==meta['model_json'] and info['calibration']==meta['calibration']
    assert files==audit.files_from(b.read(area/b.PACKED))[0]
    assert all(b.read(area/'app'/k)==v for k,v in files.items())
    proof={'program':b.shafile(Path(__file__)),'scripts':{k:b.sha(v)for k,v in siblings.items()},
           'sources':PINS,'baseline':e.ZIP,'zip':TECH,'receipt':RECEIPT,'envelope':info,'selected':CHOSEN}
    b.write(out/'start.json',b.receipt(proof))
    reports={}
    edges={}
    stable={}
    for version,py in b.CPYTHONS.items():
        for kind in ('standard','portable'):
            label='cp'+version.replace('.','')+'-'+kind
            alias=version+'-'+kind
            app=area.parent/kind/'app'
            content={k:v for k,v in files.items()if kind=='standard'or k not in audit.CACHES|{g.SUMS}}
            assert {p.relative_to(app).as_posix()for p in app.rglob('*')if p.is_file()}==set(content)
            assert all(b.read(app/k)==v for k,v in content.items())
            style='cache' if kind=='standard'else 'source'
            row=cli.run(py,app,[str(HERE/'trace48a.py'),str(app),version,style,'new'])
            stable[label]=dict(row)
            b.write(out/'traces'/(label+'.json'),b.receipt(row))
            row.pop('stable')
            assert row==init[version]['new-'+style]
            assert row['compiler']==([]if style=='cache'else ['product.py'])
            assert row['cases']==18 and row['long']==5 and row['after_compat']==row['compiler']+['plugin64.py']
            v26=cli.run(py,app,[str(HERE/'testv26.py'),'--probe',str(app),str(e.ROOT/'app'),version])
            b.write(out/'v26'/(label+'.json'),b.receipt(v26))
            expected=json.loads(e.pin(HERE/'v26-results/first/complete.json',g.packed48.CHECK))['checks']
            assert [v for v in expected if v['python']==version]==[v26]
            value=cli.run(py,app,[str(HERE/'probe48.py')])
            assert value['python']==version and value['kind']==kind
            value['cli']=cli.cli(py,app)
            b.write(out/MODE/(label+'.json'),b.receipt(value))
            checked(value,prior['reports'][label])
            count=value['checks']
            assert count['channels']==32840 and count['bad_models']==26 and value['cli']['commands']==5
            assert count['native_programs']==86 and count['original']==142 and count['artificial']==36
            reports[label]=value
            edge=cli.run(py,app,[str(HERE/'edge48.py'),tag])
            b.write(out/'edges'/(MODE+'-'+alias+'.json'),b.receipt(edge))
            checked(edge,old_edge[alias])
            assert edge['additional']['checks']['total']==15552 and edge['results']['comparisons']==576
            assert edge['results']['bad_resources']==3
            edges[alias]=edge
            print(MODE,label,'checked',value['sha'],edge['sha'],row['digest'][:16],flush=True)
    assert len({r['sha']for r in reports.values()})==len({r['sha']for r in edges.values()})==1
    assert len({r['common_sha']for r in reports.values()})==len({r['digest']for r in stable.values()})==1
    assert len({r['cases']for r in reports.values()})==1
    assert len(reports)==len(edges)==len(stable)==4
    for v in b.CPYTHONS:
        pair=[row for row in reports.values()if row['python']==v]
        assert len(pair)==2 and pair[0]['full_sha']==pair[1]['full_sha']and pair[0]['internal']==pair[1]['internal']
    summary=dict(archive=TECH,receipt=RECEIPT,reports=reports,fingerprints=True,numerical=prior['numerical'])
    common=dict(start=b.shafile(out/'start.json'),report={MODE:summary},job=usage(),
                official=False,full_training=False,release=False,speed=False,exe_launch=False,
                trace={k:r['digest']for k,r in stable.items()},compatibility=True)
    b.write(out/'edges/edge.json',b.receipt(dict(program=b.shafile(HERE/'edge48.py'),probe=b.shafile(HERE/'probe48.py'),
       jobs={MODE:edges},limits=usage())))
    b.write(out/'summary.json',b.receipt(common))
    for name in ('summary.json','edges/edge.json'):
        print('Evidence',name,b.shafile(out/name))
if __name__=='__main__':
    tag=sys.argv[1]
    assert tag.isalnum()
    try:execute(tag)
    except Exception:
        import traceback
        b.write(HERE/(tag+'-failure.txt'),traceback.format_exc().encode('utf8'))
        raise
