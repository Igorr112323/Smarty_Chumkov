"""P21b: full RU documents via 256-token document chunks + max token pooling."""
import json,math,os
from pathlib import Path
import torch
import p21_crosslingual_full5 as base

orig_select=base.select
coverage={'C_documents':0,'C_complete':0,'T_documents':0,'T_complete':0,'C_chunks':0,'T_chunks':0,'C_document_tokens':0,'T_document_tokens':0}
class_stats=[]

def predict(model,tok,row):
 doc=row['document_text'];answer=row['model_output'];raw=tok(doc,add_special_tokens=False,return_offsets_mapping=True);ids=raw['input_ids'];off=raw['offset_mapping']
 # Split original text at original token boundaries: concatenation proves character coverage.
 cuts=[0]+[off[i][0] for i in range(256,len(ids),256)]+[len(doc)]
 chunks=[doc[cuts[i]:cuts[i+1]] for i in range(len(cuts)-1)]
 assert ''.join(chunks)==doc and len(chunks)>=1
 pooled={}
 for chunk in chunks:
  enc=tok(chunk,answer,truncation='only_second',max_length=512,stride=0,padding='max_length',return_offsets_mapping=True,return_overflowing_tokens=True)
  for i,offsets in enumerate(enc['offset_mapping']):
   seq=enc.sequence_ids(i);tokens=torch.tensor([enc['input_ids'][i]]);mask=torch.tensor([enc['attention_mask'][i]])
   with torch.inference_mode():q=torch.softmax(model(input_ids=tokens,attention_mask=mask).logits[0],dim=-1)[:,1].tolist()
   for j,(a,b) in enumerate(offsets):
    if seq[j]==1 and a<b:pooled[(a,b)]=max(pooled.get((a,b),0.),float(q[j]))
 assert pooled and all(math.isfinite(x) and 0<=x<=1 for x in pooled.values())
 stage='C' if len(class_stats)<5 else 'T';coverage[stage+'_documents']+=1;coverage[stage+'_complete']+=1;coverage[stage+'_chunks']+=len(chunks);coverage[stage+'_document_tokens']+=len(ids)
 ordered=sorted(pooled);return {'offsets':ordered,'probabilities':[pooled[k] for k in ordered]},False

def select(rows,scores):
 stats={'positive':{'count':0,'max_score_bins':[0]*10},'negative':{'count':0,'max_score_bins':[0]*10}}
 for row in rows:
  c='positive' if row['spans'] else 'negative';stats[c]['count']+=1;p=max(scores[row['pair_id']]['probabilities']);stats[c]['max_score_bins'][min(9,int(p*10))]+=1
 class_stats.append(stats)
 if len(class_stats)==5:assert coverage['C_complete']/coverage['C_documents']>=.99
 return orig_select(rows,scores)

base.predict=predict;base.select=select
if __name__=='__main__':
 try:
  base.run();path=Path('out/p21-full5.json');data=json.loads(path.read_text());data['scope']='P21b full-document inference TRAIN FULL5 adaptive nonblind';data['coverage']=coverage;data['C_pair_max_score_bins']=class_stats;data['training_limit']='EN training retains original 96-token prefix; RU inference covers all document characters in chunks';assert coverage['T_complete']/coverage['T_documents']>=.99;Path('out/p21b-full5.json').write_text(json.dumps(data,sort_keys=True,separators=(',',':')))
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p21b-phase.json').write_text(json.dumps({'phase':base.PHASE,'failure_type':type(exc).__name__,'coverage':coverage}));raise
