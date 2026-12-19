"""Source-only P26 dependency audit. Does not read VAL, held, C/T emissions."""
import hashlib,json,os,subprocess,sys,tempfile,zipfile
from pathlib import Path

def api(endpoint):return json.loads(subprocess.check_output(['gh','api',endpoint]))
def shafile(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def run():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 profile=Path('docs/reports/p26-val-profile.json').read_bytes();assert json.loads(profile)['threshold']==.65
 runs={48271491330:'5a4afeb04b9553ed725e47fd10e68b3f59a0d09b',48482146980:'f6218dc4089d512fb0ca5499ce698ff84be94a30'};artifacts={}
 for run_id,sha in runs.items():
  info=api(f'repos/Igorr112323/Smarty_Chumkov/actions/runs/{run_id}');assert info['head_sha']==sha and info['status']=='completed'
  body=api(f'repos/Igorr112323/Smarty_Chumkov/actions/runs/{run_id}/artifacts?per_page=100');allarts=body['artifacts'];page=2
  while len(allarts)<body['total_count']:
   pagebody=api(f'repos/Igorr112323/Smarty_Chumkov/actions/runs/{run_id}/artifacts?per_page=100&page={page}');allarts+=pagebody['artifacts'];page+=1
  artifacts[run_id]={x['name']:x for x in allarts}
 approval=json.loads(Path('data/levers_v6_registry_approval.json').read_text());gold=api(f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{approval['artifact_id']}");assert not gold['expired'] and gold['workflow_run']['id']==approval['run_id']
 feature_spec=json.loads(Path('data/v6_final_numerical_plan.json').read_text())['sources']['features'];cache=api(f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{feature_spec['artifact_id']}");assert not cache['expired'] and cache['digest']==feature_spec['artifact_digest']
 records=[]
 with tempfile.TemporaryDirectory(dir='out') as tmp:
  for f in range(5):
   tasks=[(48271491330,f'v7-wave3-gold-e6-tv0-base-{f}-refit-A',['refit-model.safetensors','fit/fit.json','lexical/model.json','lexical/idf.json']),(48271491330,f'v7-wave3-meta-gold-e6-tv0-outer-{f}',['stronger-native-head.json']),(48482146980,f'v7-wave5-gbm-small-outer-{f}',['head.json','C-selected-policies.json']),(48482146980,f'v7-wave5-historical-{f}-refit-A',['system-meta/model.json','system-meta/actual-fit.json']+[f'final/{fam}/{name}' for fam in ('winner','silver','baseline') for name in ('base-models.json','idf.json','fit-result.json')])]
   for run_id,name,required in tasks:
    art=artifacts[run_id][name];assert not art['expired'] and art['workflow_run']['id']==run_id and art['workflow_run']['head_sha']==runs[run_id] and art['digest'].startswith('sha256:')
    target=Path(tmp)/'archive.zip'
    with target.open('wb') as out:subprocess.run(['gh','api',f"repos/Igorr112323/Smarty_Chumkov/actions/artifacts/{art['id']}/zip"],stdout=out,check=True)
    assert shafile(target)==art['digest'][7:];hashes={}
    with zipfile.ZipFile(target) as z:
     names=z.namelist()
     for member in required:
      hits=[n for n in names if n==member];assert len(hits)==1,(name,member);h=hashlib.sha256()
      with z.open(member) as stream:
       for chunk in iter(lambda:stream.read(1024*1024),b''):h.update(chunk)
      hashes[member]=h.hexdigest()
    records.append({'fold':f,'run_id':run_id,'artifact_id':art['id'],'name':name,'artifact_sha256':art['digest'][7:],'members_sha256':hashes});target.unlink();print('P26_SOURCE_OK',f,name,flush=True)
 output={'scope':'pre-VAL source-only artifact/member audit; no VAL/held bytes, no C/T member values','profile_sha256':hashlib.sha256(profile).hexdigest(),'run_id':int(os.environ['GITHUB_RUN_ID']),'source_artifacts':records,'approved_VAL_artifact_metadata':{'artifact_id':gold['id'],'digest':gold['digest'],'expired':gold['expired']},'feature_cache_artifact_metadata':{'artifact_id':cache['id'],'digest':cache['digest'],'expired':cache['expired']},'VAL_opened':False,'held_opened':False}
 Path('out/p26-source-preflight.json').write_text(json.dumps(output,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:Path('out').mkdir(exist_ok=True);run()
 except Exception as e:
  Path('out/p26-preflight-phase.json').write_text(json.dumps({'error_type':type(e).__name__,'error':str(e)[:220],'VAL_opened':False}));print('P26_PREFLIGHT_FAILED',type(e).__name__,str(e)[:220],flush=True);sys.exit(1)
