"""P28 fixed TRAIN-only structural CLI smoke, no metrics and no raw export."""
import hashlib,json,math,os,subprocess,sys,tempfile,zipfile
from pathlib import Path
import v7_ac_collect as v

ROOT=Path(__file__).resolve().parent.parent

def check(result,answer):
 assert isinstance(result,dict) and isinstance(result.get('spans'),list) and isinstance(result.get('meta'),dict)
 assert isinstance(result.get('ai_share'),(int,float)) and math.isfinite(result['ai_share']) and 0<=result['ai_share']<=1
 for s in result['spans']:
  assert type(s['start']) is int and type(s['end']) is int and 0<=s['start']<=s['end']<len(answer)
  assert isinstance(s['type'],str) and s['type'] and all(isinstance(s[k],(int,float)) and math.isfinite(s[k]) and 0<=s[k]<=1 for k in ('risk','confidence'))

def main():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and not os.environ.get('SPANVER_ACCEPTANCE')
 # Fixed source and deterministic first-fold C order; no VAL or held reader.
 binding=v.prior.committed_bindings()[0];chain=v.reader.strict_json(v.p4_member(binding,'executed-DAG.json'));ids=v.row_order(v.p4_member(binding,'own-C/C-row-order.json'));assert ids==chain['C_calibration_ids']
 gold=v.reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640');raw=v.p4_member(gold,'registry/gold-qc.json');sha=v.reader.sha(raw);assert sha=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9';body=json.loads(raw);allowed=set(ids);rows={r['pair_id']:r for r in body['items'] if r['pair_id'] in allowed};del raw,body;assert set(rows)==allowed
 pos=[];neg=[]
 for pid in ids:
  row=rows[pid]  # membership is fixed by the authenticated TRAIN own-C order
  dest=pos if row['spans'] else neg
  if len(dest)<4:dest.append(pid)
  if len(pos)==len(neg)==4:break
 assert len(pos)==len(neg)==4;selected=pos+neg;digest=hashlib.sha256(json.dumps(selected,ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
 package=ROOT/'out/p28-package/spanver-0.2.0.zip';summary={'pairs':8,'positive_by_annotation':4,'negative_by_annotation':4,'selection':'first four positive and first four negative in authenticated fold-0 own-C order; structural checks only','ids_sha256':digest,'gold_member_sha256':sha,'no_quality_counts':True,'VAL_opened':False,'held_opened':False,'checks':[]}
 with tempfile.TemporaryDirectory() as folder:
  with zipfile.ZipFile(package) as z:z.extractall(folder)
  work=Path(folder);env={**os.environ};env.pop('PYTHONPATH',None)
  for pid in selected:
   r=rows[pid];answer=work/'answer.txt';doc=work/'document.txt';answer.write_text(r['model_output'],encoding='utf8');doc.write_text(r['document_text'],encoding='utf8')
   proc=subprocess.run([sys.executable,'-m','spanver','verify','--answer',str(answer),'--document',str(doc)],cwd=work,env=env,capture_output=True,text=True,timeout=45);assert proc.returncode==0
   data=json.loads(proc.stdout);check(data,r['model_output']);summary['checks'].append({'exit_code':proc.returncode,'schema_ok':True})
 Path('out/p28-train-functional.json').write_text(json.dumps(summary,ensure_ascii=True,sort_keys=True,indent=2)+'\n');print('P28_TRAIN_FUNCTIONAL',len(selected),'schema OK; no metrics',flush=True)
if __name__=='__main__':main()
