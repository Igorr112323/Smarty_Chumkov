"""CPU text entailment with locally verified HF safetensors and tokenizer. No download path."""
import os,sys,math,json,time,hashlib,datetime
from pathlib import Path
D=Path(__file__).resolve().parent
HOME=D.parent
F=HOME.parents[1]
LIB=F/'resources/accelerated/runtime'
ACT='4e2bb96f608b9c050cdbbc090767a1edc4c7d77affe131747aab681e2df28cda'
SPECS={
 'mini':('0a71e92a985b6e1ad1828cf67ce9c459639c1dca','4ebae1ceaf6ff3498a765aa44013edecce9b45ac1dd33d603637d94b56e1871d','XLMRobertaForSequenceClassification','MoritzLaurer/multilingual-MiniLMv2-L6-mnli-xnli'),
 'mnli':('8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c','68d3393abd92397713519c203e6d3666453a32ea6cb45f62c64bae637ce08bd0','DebertaV2ForSequenceClassification','MoritzLaurer/mDeBERTa-v3-base-mnli-xnli')}
assert HOME==Path('F:/Smarty_Chumkov_work/work/w66') and D.name=='nli'
assert sys.version.split()[0]=='3.12.14'and sys.dont_write_bytecode and sys.flags.no_site and sys.flags.isolated and __debug__
assert os.environ['HF_HUB_OFFLINE']==os.environ['TRANSFORMERS_OFFLINE']=='1'
assert Path(os.environ['TEMP']).drive=='F:'and Path(os.environ['HOME']).drive=='F:'
def forbid(event,args):
    if event.startswith('socket.') and event not in ('socket.__new__','socket.gethostname'):raise RuntimeError('Network forbidden')
    if event in ('os.system','os.startfile','subprocess.Popen'):raise RuntimeError('No command')
    if event=='open' and isinstance(args[0],(str,bytes)):
        n=os.fsdecode(args[0]).lower().replace(chr(92),'/')
        if n.endswith(('.jsonl','.parquet','.ndjson','/semantic_acceptance.json','/splits.json')) or any(x in n for x in ('/qualification/','/gates/','/m7/','/m8/','/test301','/held351','/validation/','/extra/')):
            raise RuntimeError('No datasets')
        if args[2]&(os.O_WRONLY|os.O_TRUNC|os.O_CREAT|os.O_APPEND|os.O_RDWR):
            if n not in ('nul','nul:') and not n.startswith('f:/'):raise RuntimeError('Only F')
sys.addaudithook(forbid)
def sh(p):
    with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(p,data):
    assert HOME in p.resolve().parents and p.resolve()==p
    with p.open('xb')as h:h.write(data);h.flush();os.fsync(h.fileno())
    return sh(p)
def enc(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def pinned(tag):
    assert sh(D/'plan.md')==ACT and sh(sys.executable)=='c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'
    rev,sig,typ,name=SPECS[tag]
    model=F/'resources/public-models'/(tag+'-'+rev)
    assert model.resolve()==model and sh(model/'receipt.json')==sig
    item=json.loads((model/'receipt.json').read_bytes());files=item['files']
    assert item['rev']==rev and item['model']==name
    assert len(files)==7 and set(p.name for p in model.iterdir())==set(files)|{'receipt.json'}
    for n,h in files.items():
        p=model/n
        assert p.resolve()==p and not p.is_symlink()and p.parent==model and sh(p)==h
    cfg=json.loads((model/'config.json').read_bytes())
    assert cfg['architectures']==[typ]and cfg['id2label']=={'0':'entailment','1':'neutral','2':'contradiction'}
    index=F/'work/w63/optional/files.json'
    assert sh(index)=='7777d7f39c212e2c0c11d0d32de2d7bf0525f0276d6fb0c36105c39560236344'
    deps=json.loads(index.read_bytes())['runtime']
    assert len(deps)==16733
    return model,cfg,item,deps
class Engine:
    def __init__(self,tag):
        path,cfg,item,deps=pinned(tag)
        sys.path.insert(0,str(LIB))
        import torch
        torch.set_num_threads(1);torch.set_num_interop_threads(1);torch.manual_seed(20261231)
        torch.use_deterministic_algorithms(True)
        from tokenizers import Tokenizer
        from transformers import AutoModelForSequenceClassification
        self.torch=torch
        self.tok=Tokenizer.from_file(str(path/'tokenizer.json'))
        self.tok.no_padding();self.tok.no_truncation()
        self.model,load=AutoModelForSequenceClassification.from_pretrained(str(path),local_files_only=True,
             trust_remote_code=False,use_safetensors=True,output_loading_info=True)
        self.model.eval()
        assert self.model.__class__.__name__==cfg['architectures'][0]
        assert not load['missing_keys']and not load['mismatched_keys']and not load['error_msgs'],list(load)
        assert all(x.device.type=='cpu' for x in self.model.parameters())
        self.pad=cfg['pad_token_id']
        self.size=self.tok.get_vocab_size()
        assert self.size<=self.model.get_input_embeddings().num_embeddings
        self.special=self.tok.num_special_tokens_to_add(is_pair=True)
        versions={}
        for n in ['numpy','torch','tokenizers','transformers']:
            obj=sys.modules[n];pf=Path(obj.__file__).resolve()
            assert LIB in pf.parents and sh(pf)==deps[pf.relative_to(LIB).as_posix()][1]
            versions[n]=obj.__version__
        assert versions==dict(torch='2.7.1+cpu',transformers='4.53.3',tokenizers='0.21.4',numpy='2.5.5')
        self.details=dict(tag=tag,revision=item['rev'],model=item['model'],sha=item['files']['model.safetensors'],
             tok=item['files']['tokenizer.json'],versions=versions,pad=self.pad,adds=self.special,unexpected=load['unexpected_keys'],
             files=len(item['files']),storage=sum((path/n).stat().st_size for n in item['files']),library=len(deps),processor='cpu',threads=1)
    def packet(self,rows):
        ids=self.tok.encode_batch(rows)
        return [r.ids for r in ids]
    def logits(self,seq):
        t=self.torch
        assert 0<len(seq)<=64 and max(map(len,seq))<=512
        m=max(map(len,seq))
        x=t.full((len(seq),m),self.pad,dtype=t.long)
        mask=t.zeros_like(x)
        for i,ids in enumerate(seq):
            x[i,:len(ids)]=t.tensor(ids,dtype=t.long);mask[i,:len(ids)]=1
        with t.inference_mode():
            y=self.model(input_ids=x,attention_mask=mask).logits
            assert tuple(y.shape)==(len(seq),3)and t.isfinite(y).all()
        return y
def exercise(tag,name):
    folder=D/name
    assert folder.is_dir()and not(folder/'ready.json').exists()
    stamp=save(folder/'start.json',enc(dict(utc=now(),plan=ACT,tag=tag,code=sh(__file__))))
    e=Engine(tag)
    a='Выставка работает до семи вечера. В окне восемь витражей.'
    cases=[(a,b)for b in ('В окне восемь витражей.','В окне девять витражей.','Выставка не работает до семи вечера.','В саду растут фиалки.')]
    batch=e.packet(cases)
    split=[e.tok.encode(x,y).ids for x,y in cases]
    assert batch==split
    large=(a,'Вечерняя выставка открыта. '*23+'Посетители в зале.')
    longrow=e.packet([large])[0]
    assert longrow==e.tok.encode(*large).ids and len(longrow)==sum(len(e.tok.encode(v,add_special_tokens=False).ids)for v in large)+e.special
    r=e.logits(batch);s=e.logits(batch);assert e.torch.equal(r,s)
    prob=r.double().softmax(-1)
    assert (prob.sum(1)-1).abs().max()<1e-10
    out=dict(start=stamp,utc=now(),model=e.details,finite=True,rows=4,repeated_equal=True,long_row=len(longrow),batch=[len(v)for v in batch],scores=prob.tolist())
    print('Model checked',tag,save(folder/'ready.json',enc(out)),e.details['storage'],e.details['unexpected'],flush=True)
if __name__=='__main__':
    assert sys.argv[1]=='probe'
    exercise(*sys.argv[2:])
