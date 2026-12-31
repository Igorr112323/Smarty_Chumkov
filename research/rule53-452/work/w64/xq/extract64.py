"""XQ. Local inference only. Variable corpora and IDs never enter the encoder."""
from pathlib import Path
import sys,os,hashlib,time,itertools
D=Path(__file__).resolve().parent;W=D.parent
sys.path[:0]=[str(D),str(W)]
from flow64 import *
from get_open import dest,assets,verify,rev,model
P=D/'local';F=D/'transport/spanver'
def forbid(event,args):
    if event in ('socket.connect','socket.sendto','socket.getaddrinfo'):raise RuntimeError('no network')
sys.addaudithook(forbid)
assert os.environ['HF_HUB_OFFLINE']==os.environ['TRANSFORMERS_OFFLINE']=='1'
assert __debug__ and os.environ['TOKENIZERS_PARALLELISM']=='false' and os.environ['OMP_NUM_THREADS']=='1'
assert read(D/'registration.json')['plan']==sha(D/'plan.md')=='f06980dd1dd59df713ac212c727558e5d6f128916c36f54e137b29964474f61c'
def build():
    expected=read(W/'xi/link.json')['scripts']
    for name,h in expected.items():
        if name=='xi64.py':continue
        src=W/'xi/xiportable'/name
        assert sha(src)==h
        save_bytes(F/name,src.read_bytes())
    save_bytes(F/'premise64.py',(D/'premise64.py').read_bytes())
    sys.path.insert(0,str(F.parent))
    # Isolated package name so evaluator's own spanver remains untouched.
    import importlib.util
    spec=importlib.util.spec_from_file_location('localxq',F/'__init__.py')
    p=importlib.util.module_from_spec(spec)
    sys.modules['localxq']=p
    spec.loader.exec_module(p)
    from localxq import premise64
    return premise64
def frozen():
    receipt=read(dest/'receipt.json')
    assert receipt['rev']==rev and receipt['model']==model
    for name,(n,h) in assets.items():
        p=dest/name
        assert p.resolve(strict=True)==p and not p.is_symlink()
        assert verify(p,n,h)==receipt['files'][name]
    cfg=read(dest/'config.json')
    assert cfg['id2label']=={'0':'entailment','1':'neutral','2':'contradiction'}
    sys.path.insert(0,str(Path(os.environ['BDEPS63'])/'packages'))
    import torch as t,transformers as tr,tokenizers as tk,safetensors
    from transformers import DebertaV2ForSequenceClassification
    assert (t.__version__,tr.__version__,tk.__version__)==('2.7.1+cpu','4.53.3','0.21.4')
    t.set_num_threads(1)
    if t.get_num_interop_threads()!=1:t.set_num_interop_threads(1)
    t.use_deterministic_algorithms(True)
    t.manual_seed(0)
    tok=tk.Tokenizer.from_file(str(dest/'tokenizer.json'))
    tok.no_truncation();tok.no_padding()
    net,state=DebertaV2ForSequenceClassification.from_pretrained(str(dest),local_files_only=True,
       use_safetensors=True,torch_dtype=t.float32,output_loading_info=True,attn_implementation='eager')
    assert not state['missing_keys'] and not state['mismatched_keys'] and not state['error_msgs'],state
    net=net.to('cpu').eval()
    assert not net.training and t.get_num_threads()==1
    assert all(p.dtype==t.float32 for p in net.parameters())
    assert tuple(tok.token_to_id(x) for x in ('[CLS]','[SEP]','[PAD]','[UNK]'))==(1,2,0,3)
    assert tok.encode('a','1').ids==[1]+tok.encode('a',add_special_tokens=False).ids+[2]+tok.encode('1',add_special_tokens=False).ids+[2]
    return t,net,tok,dict(files=receipt['files'],revision=rev,torch=t.__version__,transformers=tr.__version__,
          tokenizers=tk.__version__,safetensors=safetensors.__version__,extras=state['unexpected_keys'],
          layers=len(net.deberta.encoder.layer),dtype="float32",count=sum(p.numel() for p in net.parameters()),id2label=cfg['id2label'])
def extraction(kind):
    rt=build()
    t,net,tok,versions=frozen()
    print('Loaded',versions['revision'],versions['count'],versions['extras'],now(),flush=True)
    assert kind in ('prepare','replay')
    snap={str(q.relative_to(D)):sha(q) for q in [D/'extract64.py',D/'get_open.py',D/'premise64.py',D/'registration.json',*sorted(F.glob('*.py'))]}
    cfg=dict(versions=versions,scripts=snap,source=sha(W/'data64.py'),plan=sha(D/'plan.md'),parent=sha(W/'xi/link.json'))
    if kind=='prepare' and not (D/'extract-start.json').exists():lock(D/'extract-start.json',dict(utc=now(),config=cfg))
    assert read(D/'extract-start.json')['config']==cfg
    g,_,_,splits,groups,record=source_train()
    cache={};words={};c=collections.Counter()
    def ids(s):
        if s not in words:words[s]=tok.encode(s,add_special_tokens=False).ids
        return words[s]
    def predict(p,h):
        d=ids(p);x=ids(h)
        c.update(premises=1,doc_available=len(d),doc_selected=min(len(d),288),ans_pieces=len(x))
        d=d[:288]
        if not x:x=[tok.token_to_id('[UNK]')]
        E=1.;C=0.
        for j in range(0,len(x),208):
            data=[1]+d+[2]+x[j:j+208]+[2]
            assert len(data)<=500
            key=tuple(data)
            c.update(segments=1,used=len(x[j:j+208]))
            if key not in cache:
                inp=t.tensor([data],dtype=t.long)
                out=net(input_ids=inp,attention_mask=t.ones_like(inp)).logits[0]
                a,b,z=t.softmax(out.double(),dim=-1).tolist()
                assert 0<=min(a,b,z)<=max(a,b,z)<=1.
                cache[key]=a,z
            a,z=cache[key]
            E=min(E,a);C=max(C,z)
        return round(E*1e6),round(C*1e6)
    ans=[];start=time.perf_counter()
    mode=sys.argv[2] if len(sys.argv)>2 else 'all'
    if mode=='verify':
        print('Preflight success',now());return
    assert mode in ('all','0','1','assemble')
    portion=25;manifest=[];unq=0;full=collections.Counter()
    with t.inference_mode():
        for lo in range(0,len(g),portion):
            hi=min(len(g),lo+portion)
            j=lo//portion
            if mode in ('0','1') and j%2!=int(mode):continue
            path=P/kind/('%04d.json'%j)
            if not path.exists():
                assert mode!='assemble'
                words.clear();cache.clear();c.clear();chunk=[]
                for i in range(lo,hi):
                    r=g[i]
                    record=[]
                    for b in rt.queries(r['document_text'],r['model_output']):
                        record.append([predict(p,s)+predict(q,s) for p,q,s in b])
                        c.update(blocks=1,statements=len(b))
                    chunk.append(record)
                write_json(path,dict(lo=lo,hi=hi,run=sha(D/'extract-start.json'),scores=chunk,counts=dict(c),unique=len(cache)))
            a=read(path)
            assert a['lo']==lo and a['hi']==hi and len(a['scores'])==hi-lo and a['run']==sha(D/'extract-start.json')
            manifest.append(sha(path));ans.extend(a['scores']);unq+=a['unique'];full.update(a['counts'])
            print(kind,mode,lo,hi,unq,round(time.perf_counter()-start,2),now(),flush=True)
    if mode in ('0','1'):return
    assert len(g)==551 and full['used']==full['ans_pieces'] and len(ans)==len(g)
    assert full['statements']==1820
    if kind=='prepare':h=write_json(P/'nli.json',ans)
    else:
        assert ans==read(P/'nli.json')
        h=sha(P/'nli.json')
    result=dict(counters=dict(full),per_portion_unique=unq,scores=h,config=sha(D/'extract-start.json'),requests=len(ans),shards=manifest)
    if kind=='replay':assert read(D/'prepare.json')['result']==result
    lock(D/(kind+'.json'),dict(utc=now(),seconds=time.perf_counter()-start,result=result))
    print(kind,h,dict(full),now(),flush=True)
if __name__=='__main__':extraction(sys.argv[1])
