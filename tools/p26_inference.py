"""Source-pinned historical 5-fold routed inference for P26; no fits."""
import hashlib,json,subprocess,zipfile
from pathlib import Path
from tools import v7_learning as l
from tools import v7_frozen_val as old
from tools import final_numeric_v6 as n
from tools import contract40_completion_inputs_v6 as cache_reader
from spanver import v7_candidate_stacking as native, v7_system_fusion as fusion
from tools.v7_wave3 import STRONGER
from tools.v7_wave5_historical import native_emissions
from tools.v7_engineering_pilot import offline
from safetensors.torch import load_file
import p24a_full5 as a
import p25_fallback as p

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'out/p26-inference'
def file_sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def extract(record,dest):
 dest.mkdir(parents=True,exist_ok=True);zip_path=dest/'source.zip'
 with zip_path.open('wb') as out:subprocess.run(['gh','api',f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{record['artifact_id']}/zip"],stdout=out,check=True)
 assert file_sha(zip_path)==record['artifact_sha256']
 with zipfile.ZipFile(zip_path) as z:
  for name,sha in record['members_sha256'].items():
   assert z.namelist().count(name)==1;target=dest/name;target.parent.mkdir(parents=True,exist_ok=True)
   with z.open(name) as src,target.open('wb') as dst:
    while True:
     b=src.read(1024*1024)
     if not b:break
     dst.write(b)
   assert file_sha(target)==sha
 zip_path.unlink();return dest

def decision():
 # Same immutable wave3 decision defining TV0/e6 model window and CPU recipe.
 meta=json.loads(subprocess.check_output(['gh','api','repos/Igorr112323/Smarty_Chumkov/actions/artifacts/16267347229']));assert not meta['expired'] and meta['workflow_run']['id']==48271491330 and meta['workflow_run']['head_sha']=='5a4afeb04b9553ed725e47fd10e68b3f59a0d09b'
 d=extract({'artifact_id':16267347229,'artifact_sha256':meta['digest'][7:],'members_sha256':{}},OUT/'decision') if False else None
 path=OUT/'decision.zip';path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('wb') as out:subprocess.run(['gh','api','repos/Igorr112323/Smarty_Chumkov/actions/artifacts/16267347229/zip'],stdout=out,check=True)
 assert file_sha(path)==meta['digest'][7:]
 with zipfile.ZipFile(path) as z:
  assert z.namelist().count('result.json')==1;raw=z.read('result.json')
 path.unlink();return json.loads(raw)['lanes']['gold-e6-tv0']['recipe'],hashlib.sha256(raw).hexdigest()

def feature_download():
 plan=json.loads((ROOT/'data/v6_final_numerical_plan.json').read_text());spec=plan['sources']['features'];d=OUT/'feature-source';d.mkdir(parents=True,exist_ok=True);packet=d/'source.zip'
 with packet.open('wb') as out:subprocess.run(['gh','api',f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{spec['artifact_id']}/zip"],stdout=out,check=True)
 assert file_sha(packet)==spec['artifact_digest'][7:]
 with zipfile.ZipFile(packet) as z:
  names=[x for x in z.namelist() if x.endswith('features.jsonl')];assert len(names)==1
  target=d/'features.jsonl'
  with z.open(names[0]) as src,target.open('wb') as dst:
   while True:
    b=src.read(1024*1024)
    if not b:break
    dst.write(b)
 packet.unlink();assert file_sha(target)==plan['feature_cache_sha256'];return target

def read_features(path,ids,split):
 wanted=set(ids);found={};dropped=0
 with path.open() as f:
  for line in f:
   if not line.strip():continue
   header=cache_reader.cached_record_header(line)
   if header['split']!=split or header['pair_id'] not in wanted:dropped+=1;continue
   row=json.loads(line);pid=row['pair_id'];assert pid not in found;found[pid]=row['table']
 assert set(found)==wanted
 return n.oof.sanitized_cache(found),dropped

def prepare():
 OUT.mkdir(parents=True,exist_ok=True);inv=json.loads((ROOT/'docs/reports/p26-source-preflight.json').read_text());assert inv['VAL_opened'] is False
 records=inv['source_artifacts'];models=[]
 for i in range(5):
  byname={r['name']:r for r in records if r['fold']==i};items={}
  for kind,name in [('base',f'v7-wave3-gold-e6-tv0-base-{i}-refit-A'),('native',f'v7-wave3-meta-gold-e6-tv0-outer-{i}'),('fusion',f'v7-wave5-gbm-small-outer-{i}'),('historical',f'v7-wave5-historical-{i}-refit-A')]:items[kind]=extract(byname[name],OUT/f'fold-{i}'/kind)
  nhead=l.read(items['native']/'stronger-native-head.json');ghead=l.read(items['fusion']/'head.json');gpolicy=l.read(items['fusion']/'C-selected-policies.json')['gbm-small__fpr_budget'];assert ghead['variant']=='gbm-small' and not ghead['C_or_T_used_for_fit'];items.update(native_head=nhead,gbm_head=ghead,gbm_policy=gpolicy)
  families={}
  for fam in ('winner','silver','baseline'):
   folder=items['historical']/'final'/fam;proof=l.read(folder/'fit-result.json');assert file_sha(folder/'base-models.json')==proof['model_sha256'] and file_sha(folder/'idf.json')==proof['idf_sha256'];families[fam]=(l.read(folder/'base-models.json'),l.read(folder/'idf.json'))
  headfile=items['historical']/'system-meta/model.json';proof=l.read(items['historical']/'system-meta/actual-fit.json');assert file_sha(headfile)==proof['model_sha256'];items.update(families=families,system_head=l.read(headfile));models.append(items)
 recipe,recipe_sha=decision();l.RECIPE=recipe;l.OUT=OUT;model,tokenizer,_=l.provision_small()
 for item in models:
  model.load_state_dict(load_file(str(item['base']/'refit-model.safetensors'),device='cpu'),strict=True);proof=l.read(item['base']/'fit/fit.json');assert proof['complete_schedule'] and l.tensor_sha(model.state_dict())==proof['final_model_sha256']
 return models,model,tokenizer,feature_download(),recipe_sha

def score(rows,cache,fold,models,model,tokenizer):
 item=models[fold];model.load_state_dict(load_file(str(item['base']/'refit-model.safetensors'),device='cpu'),strict=True)
 with offline():
  encoded=l.Encoded(rows,tokenizer,OUT/'encoded'/str(fold));encoder=l.infer(model,encoded,rows) if rows else {}
 _,lexical=old.apply_lexical(rows,encoder,item['base']/'lexical')
 original=native.PARAMETERS
 try:
  native.PARAMETERS=STRONGER;frozen=native.apply_meta(rows,encoder,lexical,item['native_head']) if rows else {}
 finally:native.PARAMETERS=original
 tables={name:n.score_base(rows,model_v,idf,name,cache) for name,(model_v,idf) in item['families'].items()};system=native_emissions(rows,n.combine_tables(rows,tables,'gbm',item['system_head'])) if rows else {}
 gbm=fusion.apply_meta(rows,{'small':encoder},lexical,system,item['gbm_head']) if rows else {}
 return frozen,gbm
