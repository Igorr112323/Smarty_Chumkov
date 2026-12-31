"""XL. Local inference only. Variable corpora and IDs never enter the encoder."""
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
assert read(D/'registration.json')['plan']==sha(D/'plan.md')=='92af6a64660ece5180c7646ba36333b53aee70194ac100197d47bfd9a68087f8'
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
    spec=importlib.util.spec_from_file_location('localxl',F/'__init__.py')
    p=importlib.util.module_from_spec(spec)
    sys.modules['localxl']=p
    spec.loader.exec_module(p)
    from localxl import premise64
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
    from transformers import XLMRobertaForSequenceClassification,XLMRobertaTokenizerFast
    assert (t.__version__,tr.__version__,tk.__version__)==('2.7.1+cpu','4.53.3','0.21.4')
    t.set_num_threads(1)
    if t.get_num_interop_threads()!=1:t.set_num_interop_threads(1)
    t.use_deterministic_algorithms(True)
    t.manual_seed(0)
    tok=XLMRobertaTokenizerFast.from_pretrained(str(dest),local_files_only=True)
    net,state=XLMRobertaForSequenceClassification.from_pretrained(str(dest),local_files_only=True,
       use_safetensors=True,output_loading_info=True,attn_implementation='eager')
    assert not state['missing_keys'] and not state['mismatched_keys'] and not state['error_msgs'],state
    net=net.to('cpu').eval()
    assert not net.training and t.get_num_threads()==1
    assert (tok.bos_token_id,tok.sep_token_id,tok.pad_token_id)==(0,2,1)
    return t,net,tok,dict(files=receipt['files'],revision=rev,torch=t.__version__,transformers=tr.__version__,
          tokenizers=tk.__version__,safetensors=safetensors.__version__,extras=state['unexpected_keys'],
          layers=len(net.roberta.encoder.layer),count=sum(p.numel() for p in net.parameters()),id2label=cfg['id2label'])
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
        if s not in words:words[s]=tok(s,add_special_tokens=False,verbose=False)['input_ids']
        return words[s]
    def predict(p,h):
        d=ids(p);x=ids(h)
        c.update(premises=1,doc_available=len(d),doc_selected=min(len(d),288),ans_pieces=len(x))
        d=d[:288]
        if not x:x=[tok.unk_token_id]
        E=1.;C=0.
        for j in range(0,len(x),208):
            data=tok.build_inputs_with_special_tokens(d,x[j:j+208])
            assert len(data)<=500 and data==[0]+d+[2,2]+x[j:j+208]+[2]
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
    with t.inference_mode():
        for i,r in enumerate(g):
            while_row=[]
            for b in rt.queries(r['document_text'],r['model_output']):
                while_row.append([predict(p,s)+predict(q,s) for p,q,s in b])
                c.update(blocks=1,statements=len(b))
            ans.append(while_row)
            if (i+1)%50==0:print(kind,i+1,len(cache),round(time.perf_counter()-start,2),now(),flush=True)
    assert len(g)==551 and c['used']==c['ans_pieces'] and len(ans)==len(g)
    h=write_json(P/'nli.json',ans)
    result=dict(counters=dict(c),unique=len(cache),scores=h,config=sha(D/'extract-start.json'),requests=len(ans))
    if kind=='replay':assert read(D/'prepare.json')['result']==result
    lock(D/(kind+'.json'),dict(utc=now(),seconds=time.perf_counter()-start,result=result))
    print(kind,result,now(),flush=True)
if __name__=='__main__':extraction(sys.argv[1])
