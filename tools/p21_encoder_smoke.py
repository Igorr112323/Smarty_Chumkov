"""P21 synthetic-only multilingual encoder CPU fit benchmark."""
import json,os,time,resource,hashlib
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
import torch
from transformers import AutoTokenizer,AutoModelForTokenClassification
REPO='FacebookAI/xlm-roberta-base';PHASE='metadata'
def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
 torch.set_num_threads(2);torch.manual_seed(20261217);info=HfApi().model_info(REPO);rev=info.sha;card=info.card_data.to_dict() if info.card_data else {};assert len(rev)==40 and card.get('license')=='mit'
 PHASE='provision';tok=AutoTokenizer.from_pretrained(REPO,revision=rev,use_fast=True);model=AutoModelForTokenClassification.from_pretrained(REPO,revision=rev,num_labels=2);model.train()
 PHASE='fit';opt=torch.optim.SGD(model.parameters(),lr=1e-5);batch=tok(['Synthetic evidence text.']*2,['Synthetic response to evaluate.']*2,return_tensors='pt',padding='max_length',max_length=256,truncation=True);labels=torch.zeros_like(batch['input_ids']);start=time.monotonic()
 for _ in range(2):
  opt.zero_grad(set_to_none=True);loss=model(**batch,labels=labels).loss;loss.backward();opt.step()
 fit=(time.monotonic()-start)/2;model.eval();start=time.monotonic()
 with torch.inference_mode():model(**batch)
 infer=(time.monotonic()-start)/2
 out={'repo':REPO,'revision':rev,'license':card['license'],'fit_seconds_per_batch2_256':fit,'infer_seconds_per_pair_256':infer,'max_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'synthetic_only':True,'run_id':int(os.environ['GITHUB_RUN_ID'])}
 Path('out/p21-smoke.json').write_text(json.dumps(out,sort_keys=True))
if __name__=='__main__':
 Path('out').mkdir(exist_ok=True)
 try:run()
 except Exception as exc:
  Path('out/p21-smoke.json').write_text(json.dumps({'failure_type':type(exc).__name__,'failure_message':str(exc)[:300],'phase':PHASE}));raise
