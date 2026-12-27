"""Optional task-finetuned joint document/candidate CLS verifier.

No corpora or fitting at runtime. SHA-bound trusted CI TorchScript only; no
pickle fallback. This auxiliary score never replaces the original extractor.
All text/token/input reuse is bounded to one request, not across users.
"""
import hashlib
import json
import math
from pathlib import Path
from . import model_features

SCHEMA='joint-candidate-verifier-v1'
DOC_TOKENS=160
CLAIM_TOKENS=96
BATCH=16
FILES={'model.pt','tokenizer.json','config.json'}
CACHE=512


def bound_files(head_path, specification):
    try:
        folder=specification['directory']
        if not isinstance(folder,str) or not folder or Path(folder).is_absolute() or len(Path(folder).parts)!=1 or folder in ('.','..') or '\\' in folder:
            raise ValueError('verifier directory must be a single relative artifact directory')
        if (specification['schema']!=SCHEMA or type(specification['beta'])not in (int,float)
                or not (0.<specification['beta']<1.)):
            raise ValueError('verifier schema/beta invalid')
        pins=specification['files_sha256']
        if set(pins)!=FILES or any(not isinstance(v,str)or len(v)!=64 or any(c not in '0123456789abcdef'for c in v)for v in pins.values()):
            raise ValueError('verifier requires exact complete component SHA pins')
        paths=[Path(head_path).absolute().parent/folder/name for name in sorted(FILES)]
        for path in paths:
            if path.is_symlink()or any(p.is_symlink()for p in path.parents)or not path.is_file()or path.stat().st_nlink!=1:
                raise ValueError('verifier requires regular non-aliased files and parents')
        if {p.name for p in paths[0].parent.iterdir()}!=FILES:
            raise ValueError('unexpected verifier artifact membership')
        return paths
    except (KeyError,TypeError,ValueError,OSError)as e:
        raise model_features.ModelUnavailable('invalid paired verifier: '+str(e))from e


def verify_files(head_path,specification):
    """Check membership AND bytes even on a warm predictor-cache hit.

    Filesystems can coalesce equal-size writes into identical stat values.
    The optional verifier therefore does not use stat-only SHA memoization.
    This integrity cost is included in ordinary cold/warm benchmark timings.
    """
    paths=bound_files(head_path,specification)
    for path in paths:
        digest=hashlib.sha256()
        with path.open('rb')as handle:
            for block in iter(lambda:handle.read(1024*1024),b''):digest.update(block)
        if digest.hexdigest()!=specification['files_sha256'][path.name]:
            raise model_features.ModelUnavailable('paired verifier component SHA mismatch')
    return paths


class Inputs:
    """Top1 lexical document context, ALL contiguous candidate token windows."""
    def __init__(self,encode,cls_id,sep_id,document):
        self.encode,self.cls,self.sep=encode,cls_id,sep_id
        self.pieces,self.stems=model_features.index_chunks(document)
        self.docs,self.fragments,self.retrieval={},{},{}
        self.statistics={'candidate_rows':0,'windows':0,'unique_tokenizations':0}

    def for_fragment(self,text):
        self.statistics['candidate_rows']+=1
        ids=self.fragments.get(text)
        if ids is None:
            ids=self.encode(text);self.statistics['unique_tokenizations']+=1
            if len(self.fragments)<CACHE and len(text)<=4096:self.fragments[text]=ids
        retrieved=self.retrieval.get(text)
        if retrieved is None:
            retrieved=model_features.retrieve(text,self.pieces,self.stems,top=1)
            if len(self.retrieval)<CACHE and len(text)<=4096:self.retrieval[text]=retrieved
        if retrieved:
            index=retrieved[0]
            doc=self.docs.get(index)
            if doc is None:
                doc=self.encode(self.pieces[index])[:DOC_TOKENS]
                if len(self.docs)<256:self.docs[index]=doc
        else:doc=[]
        result=[]
        for begin in range(0,max(1,len(ids)),CLAIM_TOKENS):
            claim=ids[begin:begin+CLAIM_TOKENS]
            sequence=(self.cls,*doc,self.sep,*claim,self.sep)
            types=(0,)*(len(doc)+2)+(1,)*(len(claim)+1)
            result.append((sequence,types))
        self.statistics['windows']+=len(result)
        return result


def score_rows(rows,answer,builder,forward_batch):
    """Batch/deduplicate exact auxiliary inputs, keep EVERY candidate row."""
    cache={};output=[];forwards=unique=0
    for begin in range(0,len(rows),32):
        block=rows[begin:begin+32];keys=[];pending={}
        for row in block:
            inputs=builder.for_fragment(answer[row['start']:row['end']+1]);keys.append(inputs)
            for key in inputs:
                if key not in cache:pending.setdefault(key,None)
        items=list(pending)
        for i in range(0,len(items),BATCH):
            batch=items[i:i+BATCH];values=forward_batch(batch);forwards+=1;unique+=len(batch)
            if len(values)!=len(batch)or any(not math.isfinite(v)or not 0. <= v <= 1. for v in values):
                raise model_features.ModelUnavailable('invalid paired verifier output')
            pending.update(zip(batch,values))
        for inputs in keys:
            output.append(max(cache[key]if key in cache else pending[key]for key in inputs))
        for key,value in pending.items():
            if len(cache)<CACHE:cache[key]=value
    return output,{**builder.statistics,'batch_forwards':forwards,'unique_joint_inputs_encoded':unique}


def blend(table,risks,beta):
    if len(risks)!=len(table['rows']):raise ValueError('one paired risk required for each candidate')
    return dict(table,rows=[dict(r,paired_risk=p,risk=(1.-beta)*r['risk']+beta*p)for r,p in zip(table['rows'],risks)])


class Verifier:
    def __init__(self,head_path,specification,source_encoder_sha):
        paths=verify_files(head_path,specification);folder=paths[0].parent
        config=json.loads((folder/'config.json').read_text())
        if (config.get('schema')!=SCHEMA or config.get('source_encoder_sha256')!=source_encoder_sha
                or config.get('document_tokens')!=DOC_TOKENS or config.get('claim_tokens')!=CLAIM_TOKENS
                or config.get('document_top')!=1 or config.get('window_pool')!='max-all-windows'
                or not isinstance(config.get('torch_version'),str)or not config['torch_version']):
            raise model_features.ModelUnavailable('paired verifier source/input semantics mismatch')
        import torch
        from tokenizers import Tokenizer
        if config['torch_version']!=torch.__version__:
            raise model_features.ModelUnavailable('paired verifier requires exact CI Torch version')
        self.torch=torch;self.model=torch.jit.load(str(folder/'model.pt'),map_location='cpu').eval()
        self.tokenizer=Tokenizer.from_file(str(folder/'tokenizer.json'))
        self.tokenizer.no_padding();self.tokenizer.no_truncation()
        self.cls,self.sep,self.pad=(config[k]for k in ('cls_token_id','sep_token_id','pad_token_id'))
        self.beta=specification['beta']

    def forward_batch(self,items):
        torch=self.torch;width=max(len(ids)for ids,_ in items)
        ids=torch.tensor([list(x)+[self.pad]*(width-len(x))for x,_ in items],dtype=torch.long)
        mask=torch.tensor([[1]*len(x)+[0]*(width-len(x))for x,_ in items],dtype=torch.long)
        types=torch.tensor([list(t)+[0]*(width-len(t))for _,t in items],dtype=torch.long)
        with torch.inference_mode(),torch.jit.optimized_execution(False):
            return self.model(ids,mask,types).tolist()

    def scores(self,table,answer,document):
        builder=Inputs(lambda text:self.tokenizer.encode(text,add_special_tokens=False).ids,self.cls,self.sep,document)
        return score_rows(table['rows'],answer,builder,self.forward_batch)

    def apply(self,table,answer,document):
        risks,stats=self.scores(table,answer,document)
        return blend(table,risks,self.beta),stats
