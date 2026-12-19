"""Fine-tune the last real transformer block with token supervision on A.
Evaluation/decoding of the saved scores is restricted to C and val.
"""
import copy,json
from pathlib import Path
from time import perf_counter
import torch
from torch import nn
from torch.nn import functional as F
from spanver.model_features import load_model
from spanver.claim_inference import tasks
from spanver.v7_inputs import nested_graph
from tools.claim_study import examples
from tools.recovery_study import views

def inputs(b,rows):
    features=[]
    for i,r in enumerate(rows):
        a=r['model_output']
        _,_,source,_=next(tasks(a,r['document_text']))
        enc=b['tokenizer'](a,source,truncation=True,max_length=224,return_tensors='pt',
                            return_offsets_mapping=True)
        include=enc.sequence_ids(0)
        offsets=enc.pop('offset_mapping')[0].tolist()
        xy=[(l,h-1) if j==0 and h>l else (-1,-1) for (l,h),j in zip(offsets,include)]
        with torch.no_grad():
            h=b['model'](**enc,output_hidden_states=True).hidden_states[-2][0]
        features.append((h,xy))
    return features

def labels(rows,tokens,ids):
    target={}
    for i in ids:
        row,xy=rows[i],tokens[i][1]
        length=len(row['model_output'])
        target[i]=torch.tensor([[int(any(g['start']<=h and g['end']>=l and
                           (j==0 or 2*(g['end']+1-g['start'])<length) for g in row['spans']))
                          for j in (0,1)] for l,h in xy],dtype=torch.float32)
    return target

class Net(nn.Module):
    def __init__(self,layer):
        super().__init__()
        self.block=copy.deepcopy(layer).requires_grad_(True)
        self.out=nn.Sequential(nn.Dropout(.18),nn.Linear(312,2))
        self.state=nn.Sequential(nn.Dropout(.18),nn.Linear(312,3))
    def forward(self,h,mask,am):
        z=self.block(h,attention_mask=(~mask[:,None,None,:]).float()*-10000.)[0]
        p=(z*am[...,None]).sum(1)/am.sum(1,keepdim=True).clamp(min=1)
        return self.out(z),self.state(p)

def fit(b,rows,tokens,A,ids,k):
    torch.manual_seed(1700+k)
    net=Net(b['model'].encoder.layer[-1])
    y=labels(rows,tokens,A)
    params=[dict(params=net.block.parameters(),lr=.00012),
            dict(params=list(net.out.parameters())+list(net.state.parameters()),lr=.0025)]
    opt=torch.optim.AdamW(params,weight_decay=.025)
    def batch(ix):
        h=nn.utils.rnn.pad_sequence([tokens[i][0] for i in ix],batch_first=True)
        lengths=torch.tensor([len(tokens[i][0]) for i in ix])
        am=nn.utils.rnn.pad_sequence([torch.tensor([l>=0 for l,r in tokens[i][1]]) for i in ix],batch_first=True)
        return (h,torch.arange(h.size(1))[None,:]<lengths[:,None],am)
    result={}
    for epoch in range(4):
        net.train()
        order=[A[i] for i in torch.randperm(len(A)).tolist()]
        for j in range(0,len(order),12):
            ix=order[j:j+12]
            data=batch(ix)
            mask=data[-1]
            target=nn.utils.rnn.pad_sequence([y[i] for i in ix],batch_first=True)
            klass=torch.tensor([2 if any(2*(s['end']+1-s['start'])>=len(rows[i]['model_output'])
                                    for s in rows[i]['spans']) else int(bool(rows[i]['spans'])) for i in ix])
            opt.zero_grad(set_to_none=True)
            raw,logits=net(*data)
            token=F.binary_cross_entropy_with_logits(raw[mask],target[mask],pos_weight=torch.tensor([1.7,5.]))
            loss=token+.6*F.cross_entropy(logits,klass)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(),1.)
            opt.step()
        if epoch in (1,3):
            net.eval()
            records=[]
            with torch.no_grad():
                for j in range(0,len(ids),16):
                    ix=ids[j:j+16]
                    data=batch(ix)
                    out,logits=net(*data)
                    for i,p,w in zip(ix,logits.softmax(1),out.sigmoid()):
                        parts=[[l,h,round(float(f[0]),6),round(float(f[1]),6)] for (l,h),f
                               in zip(tokens[i][1],w) if l>=0]
                        records.append([i,p.tolist(),parts])
            result[str(epoch+1)]=records
        print('fold',k,'epoch',epoch+1,flush=True)
    return result

def main():
    torch.set_num_threads(2)
    start=perf_counter()
    rows=examples()
    b=load_model('models/rubert-tiny2')
    tokens=inputs(b,rows)
    print('tokens',len(tokens),round(perf_counter()-start,2),flush=True)
    for chain in nested_graph(rows[:551])['chains']:
        k=chain['outer_fold']
        a=[i for i,r in enumerate(rows[:551]) if r['pair_id'] in set(chain['A_fit_ids'])]
        ids=[d['i'] for d in views(k,'c')+views(k,'v')]
        assert set(ids).isdisjoint(a)
        report=fit(b,rows,tokens,a,ids,k)
        Path(f'out/tagger-{k}.json').write_text(json.dumps(report,separators=(',',':')),'utf8')
        print('seconds',round(perf_counter()-start,2),flush=True)
if __name__=='__main__':
    main()
