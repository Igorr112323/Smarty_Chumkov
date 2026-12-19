"""Layer/conditioning study: mask only source keys, retain the same answer positions."""
from tools.check_ranks import read
from spanver.model_features import (load_model, index_chunks, retrieve, FRAGMENT_TOKENS,
    SEGMENT_TOKENS, lexical_token_channels)
from spanver.model_score import verify_model
from spanver.measurement import measure
from pathlib import Path
import json
import math

WEIGHTS='models/rubert-tiny2'

def features(b,a,d):
    tok=b['tokenizer']
    torch=b['torch']
    enc=tok(a,add_special_tokens=False,return_offsets_mapping=True)
    offs, ids=enc['offset_mapping'], enc['input_ids']
    pieces, stems=index_chunks(d)
    lex=lexical_token_channels(a,d,offs)
    rows=[]
    for k in range(0,len(ids),FRAGMENT_TOKENS):
        ans=ids[k:k+FRAGMENT_TOKENS]
        f=a[offs[k][0]:offs[k+len(ans)-1][1]]
        indices=list(retrieve(f,pieces,stems))
        doc=tok(pieces[indices[0]],add_special_tokens=False,truncation=True,max_length=SEGMENT_TOKENS)['input_ids'] if indices else []
        seq=[tok.cls_token_id]+doc+[tok.sep_token_id]+ans+[tok.sep_token_id]
        start=len(doc)+2
        x=torch.tensor([seq,seq])
        mask=torch.ones_like(x)
        mask[1,1:start-1]=0
        with torch.inference_mode():
            y=b['model'](input_ids=x,attention_mask=mask,output_hidden_states=True,output_attentions=True)
            channels=[]
            for j in (0,-1):
                att=y.attentions[j][0].mean(dim=0)[start:-1,1:start-1]
                total=att.sum(dim=1)
                norm=att/total.unsqueeze(1).clamp_min(1e-12)
                entropy=-(norm*norm.clamp_min(1e-12).log()).sum(dim=1)/math.log(max(2,len(doc)))
                hidden=y.hidden_states[1 if j==0 else -1]
                h=hidden[0,start:-1]
                cosine=torch.nn.functional.cosine_similarity
                agreement=cosine(h,hidden[0,1:start-1].mean(0)) if doc else total*0
                contrast=1-cosine(h,hidden[1,start:-1])
                channels.extend([total,entropy,agreement,contrast])
            for i,v in enumerate(torch.stack(channels,dim=1).tolist()):
                rows.append([*offs[k+i],*[round(z,6) for z in v],*lex[k+i]])
    return rows

def run():
    b=load_model(WEIGHTS)
    b['torch'].set_num_threads(2)
    train=[r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    val=read('val')
    pred=[]
    for r in val:
        pred.append(verify_model(r['model_output'],r['document_text'],WEIGHTS)['spans'])
    stats=measure(val,pred)
    Path('out/model-val.json').write_text(json.dumps(stats,indent=2)+'\n','utf8',newline='\n')
    print(stats,flush=True)
    with Path('out/layers.jsonl').open('w',encoding='utf8',newline='\n') as out:
        for i,r in enumerate(train+val):
            row=features(b,r['model_output'],r['document_text'])
            print(json.dumps(row,allow_nan=False),file=out)
            if i%100==0:
                print(i,flush=True)

if __name__=='__main__':
    run()
