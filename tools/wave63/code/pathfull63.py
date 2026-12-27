"""Compare full product.verify paths to earlier out-of-fold controls. No validation or acceptance."""
from pathfit63 import *
import subprocess
from review63 import checkrows
import recount63
from collections import defaultdict
WORKER=CODE/'pathchild63.py'
VERSION='1.0.0'
IDENT={'base':['raw','p0_N'],'D':['D-P-25858'],'Q':['Q-18651'],'E2':['Q-18651']}
def suite(path,n):
    assert re.fullmatch('suite-[a-z0-9]{1,12}',n)
    return path/n
def initial(path):
    reg=bind()
    assert reg=='1f45b740aa48f99813b5958c2559e1174b481aa1e6cb36a0f0e5825bf80dc73d'
    fits=read(path/'fit.json')
    assert fits['reg']==reg and fits['original']==sha(path/'full.json') and fits['start']==sha(path/'start.json')
    assert len(fits['fits'])==10
    for label,h in fits['fits'].items():
        proof=path/'fit'/(label+'.json')
        assert h==sha(proof)
        assert read(proof)['parameters']==sha(path/'params'/(label+'.z'))
    return dict(reg=reg,training=sha(path/'fit.json'),program=sha(Path(__file__)),worker=sha(WORKER),
          protocols=VERSION,estimates=IDENT,runtimes=VERS)
def layout(stage,obj,folder):
    with zipfile.ZipFile(PACK[stage]) as z:
        assert z.testzip() is None
        original={name:z.read(name) for name in z.namelist()
                  if (name.startswith('spanver/') or (stage=='D' and name.startswith('tools/') and name.endswith('.py'))) and not name.endswith('.pyc')}
    files=dict(original)
    fast='-'
    model=''
    if stage=='base':
        name='spanver/ranker_weights.json'
        cfg=json.loads(files[name])
        cfg['candidate']=obj['base']['D1']
        cfg['pair']=obj['base']['gate']
        files[name]=(json.dumps(cfg,ensure_ascii=False,indent=2)+'\n').encode()
        model=bytedigest(files[name])
        changed=[]
        for n in (name,'spanver/precision_config.json','spanver/type_thresholds.json','spanver/span_confidence.json',
                  'spanver/multispan_config.json','spanver/model_head.json'):
            a,b=bytedigest(original[n]).encode(),bytedigest(files[n]).encode()
            assert a!=b
            changed.append((a,b))
            for key,content in files.items():
                if key!=n and a in content:
                    assert key.endswith('.json')
                    files[key]=content.replace(a,b)
        for fn,prev in original.items():
            if fn==name:continue
            test=files[fn]
            for a,b in reversed(changed):test=test.replace(b,a)
            assert test==prev
        files['fast.json']=jbytes(obj['base']['fast'])
        fast=bytedigest(files['fast.json'])
    elif stage=='D':
        name='spanver/compact62.dat'
        cfg=json.loads(zlib.decompress(files[name]))
        assert cfg['name']=='D-P-25858'
        cfg['teacher'].update(obj['base'])
        assert set(cfg['teacher'])==set(obj['base'])|{'policy'}
        cfg['models']['DP:F']=obj['model']
        cfg['theta']=obj['lm']
        files[name]=zlib.compress(jbytes(cfg),9)
        model=bytedigest(files[name])
        files['spanver/release62.py']=("SHA256 = '"+model+"'\nNAME = "+repr(cfg['name'])+"\nTHETA = "+repr(cfg['theta'])+"\n").encode()
    else:
        assert stage in ('Q','E2')
        name='spanver/compact63.dat'
        cfg=json.loads(zlib.decompress(files[name]))
        assert cfg['name']=='Q-18651'
        cfg['weights']['theta']=obj['theta']
        files[name]=zlib.compress(jbytes(cfg),9)
        model=bytedigest(files[name])
        key='spanver/product.py'
        assert files[key].count(bytedigest(original[name]).encode())==1
        files[key]=files[key].replace(bytedigest(original[name]).encode(),model.encode())
    assert files['spanver/web.py']==original['spanver/web.py']==(ROOT/'spanver/web.py').read_bytes()
    assert files['spanver/share_calibration.json']==original['spanver/share_calibration.json']
    changes={n:bytedigest(blob) for n,blob in files.items() if original.get(n)!=blob}
    listing=''.join(bytedigest(blob)+'  '+n+'\n' for n,blob in sorted(files.items())).encode('ascii')
    files['OOF-SHA256.txt']=listing
    for n,v in files.items():
        out=folder/n
        assert out.resolve()==out and folder in out.parents
        if out.exists():assert out.read_bytes()==v
        else:add(out,v)
    assert {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}==set(files)
    return dict(archive=sha(PACK[stage]),manifest=bytedigest(listing),fast=fast,model=model,changed=changes,
           web=bytedigest(files['spanver/web.py']),calibration=bytedigest(files['spanver/share_calibration.json']))
def run(folder,mat,version,inputs):
    exe=Path(os.environ['PY10']) if version==VERS[0] else Path(sys.executable)
    proc=subprocess.run([str(exe),'-I','-B','-S','-X','utf8',str(WORKER),mat['manifest'],mat['fast']],
          cwd=folder,input=zlib.compress(jbytes(inputs),3),capture_output=True,timeout=3600)
    if proc.returncode:
        lines=proc.stderr.decode('utf8',errors='replace').splitlines()
        safe=[line for line in lines if ('pathchild63.py' in line or line.strip().endswith('Error') or line.strip().startswith('assert '))]
        print('Worker failed',version,folder.parent.name,folder.name,safe[-6:],flush=True)
        raise RuntimeError('see local wrapper checks')
    data=json.loads(zlib.decompress(proc.stdout))
    assert data['version']==version and data['executable']==sha(exe)
    assert data['manifest']==mat['manifest'] and data['count']==len(inputs)==len(data['outputs'])
    return data
def reference(s):
    old=unpack(RUN/'audit'/(s+'_control.z'))
    d=unpack(RUN/'oldrun/D/P_coords.z')
    q=unpack(RUN/'Q/coords.z')
    out={}
    for side in ('C','T'):
        key=s+'.'+side
        out[side]={'raw':old[key]['raw'],'p0_N':old[key]['p0_N'],'D-P-25858':d[key]['25858'],'Q-18651':q[key]['18651']}
    return out
def before(s,side,label):
    key=s+'.'+side
    if label=='Q-18651':return read(RUN/'Q/results.json')['metrics'][key]['18651']
    return read(RUN/'certificates/controls.json')['metrics'][key][label]
def inspect_side(side,ids,body,inputs,labels,old):
    seen={}
    for label in labels:
        predicted=[]
        for out,(a,d) in zip(body,inputs,strict=True):
            spans=out['spans']
            if label=='p0_N':
                with lexical_session():
                    spans=rule53.transform(spans,a,d)
            pts=coords(spans)
            assert all(0<=l<=h<len(a) for l,h in pts)
            predicted.append(pts)
        ref=[recount63.tos(old[side][label][i]) for i in ids]
        errors=sum(left!=right for left,right in zip(predicted,ref,strict=True))
        seen[label]=dict(coords=digest(predicted),ref=digest(ref),different=errors,n=len(ids),
                         spans=sum(map(len,predicted)),assigned=digest(ids),pairs=predicted)
    return seen
def compare(a,b):
    assert len(a)==len(b)
    return dict(n=len(a),different=sum(jbytes(l)!=jbytes(r) for l,r in zip(a,b)),
                spans=sum(jbytes(l['spans'])!=jbytes(r['spans']) for l,r in zip(a,b)),
                risk=sum(l['answer_risk']!=r['answer_risk'] for l,r in zip(a,b)),
                share=sum(l['ai_share']!=r['ai_share'] for l,r in zip(a,b)),
                first=digest(a),second=digest(b))
def main(path,ds,mode):
    prior=initial(path)
    p=ds/'start.json'
    if mode=='new':
        assert not ds.exists()
        add(p,jbytes(dict(utc=now(),**prior)))
    assert {k:v for k,v in read(p).items() if k!='utc'}==json.loads(jbytes(prior))
    gold,v,t,f,grp,rec=source()
    refs=[recount63.evidence(r) for r in gold]
    scopehash={}
    for s,assignment in f.items():
        old=reference(s)
        aggregate=defaultdict(lambda:[None]*len(gold))
        runs={}
        for j in range(5):
            label=s+str(j)
            src=path/'fit'/(label+'.json')
            saved=read(src)
            train,c,test=role(assignment,j)
            assert [digest(ix) for ix in [train,c,test]]==[saved[x] for x in ('train','c','t')]
            obj=unpack(path/'params'/(label+'.z'))
            combined=c+test
            inputs=[[gold[i]['model_output'],gold[i]['document_text']] for i in combined]
            comparisons={}
            agents={}
            dirs={}
            details=ds/label
            for stage,models in IDENT.items():
                layout_meta=layout(stage,obj,details/stage)
                dirs[stage]=layout_meta
                for version in VERS:
                    item=stage+'-'+version
                    stor=details/(item+'.z')
                    receipt=details/(item+'.json')
                    if receipt.is_file():
                        assert sha(stor)==read(receipt)['response']
                        data=unpack(stor)
                    else:
                        data=run(details/stage,layout_meta,version,inputs)
                        blob=zlib.compress(jbytes(data),3)
                        if stor.is_file():assert blob==stor.read_bytes()
                        else:add(stor,blob)
                    outputs=data.pop('outputs')
                    agents[item]=outputs
                    sides={}
                    for key,ix,pairs,preds in [('C',c,inputs[:len(c)],outputs[:len(c)]),('T',test,inputs[len(c):],outputs[len(c):])]:
                        result=inspect_side(key,ix,preds,pairs,models,old)
                        for name,stats in result.items():
                            sequence=aggregate[(version,key,stage,name)]
                            for idx,z in zip(ix,stats.pop('pairs'),strict=True):
                                assert sequence[idx] is None
                                sequence[idx]=z
                        sides[key]=result
                    status=lock(receipt,dict(utc=now(),layout=layout_meta,training=sha(src),start=sha(p),side=sides,
                            hash=digest(outputs),response=sha(stor),**data))
                    print(label,stage,version,'checked',len(combined),'coordinates changed',
                         sum(num['different'] for values in sides.values() for num in values.values()),now(),flush=True)
                comparisons[stage]=compare(*(agents[stage+'-'+eng] for eng in VERS))
            for eng in VERS:comparisons[eng]=compare(agents['Q-'+eng],agents['E2-'+eng])
            report=details/'complete.json'
            lock(report,dict(utc=now(),fold=label,training=sha(src),start=sha(p),comparisons=comparisons,
                        receipts={n:sha(details/(n+'.json')) for n in agents}))
            runs[label]=sha(report)
        proofs=[]
        nsame=0
        for (version,side,stage,name),values in sorted(aggregate.items()):
            assert all(item is not None for item in values)
            assign=[(k-int(side=='C'))%5 for k in assignment]
            project=slim(test_set(gold,values,assign))
            independent=checkrows(refs,values,assign)
            assert jbytes(project)==jbytes(independent)
            ref=before(s,side,name)
            delta=sum(a!=recount63.tos(b) for a,b in zip(values,old[side][name],strict=True))
            assert ref['coords']==digest(old[side][name])
            assert (ref['coords']==project['coords'])==(delta==0)
            same=jbytes(project)==jbytes(ref)
            proofs.append(dict(version=version,side=side,stage=stage,name=name,rows=len(values),measured=project,
               earlier=ref,same=same,different=delta))
            nsame+=same
        assert len(proofs)==20
        summary=ds/(s+'.json')
        lock(summary,dict(utc=now(),start=sha(p),runs=runs,scope=s,same=nsame,proofs=proofs))
        scopehash[s]=sha(summary)
        print(s,'20 series',nsame,'equal',scopehash[s],now(),flush=True)
    result=lock(ds/'complete.json',dict(utc=now(),start=sha(p),reports=scopehash,
        product_calls=2*2*2*4*551,comparisons=2*2*2*5*551,
        protected_calls=0,val_calls=0,semantic_calls=0,selection=False))
    print('Full paths',sha(ds/'complete.json'),now(),flush=True)
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==4 and sys.argv[3] in ('new','resume')
    target=root(sys.argv[1])
    main(target,suite(target,sys.argv[2]),sys.argv[3])
