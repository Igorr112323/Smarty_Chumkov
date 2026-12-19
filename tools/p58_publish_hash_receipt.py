"""Copy only validated hash-only receipt from completed P58 job; no data opens."""
import json,re,sys
from pathlib import Path
root=Path(sys.argv[1]);out=Path('docs/reports');out.mkdir(parents=True,exist_ok=True)
def load(name):return json.loads((root/('p58-'+name+'.json')).read_bytes())
def digest(x):return isinstance(x,str) and bool(re.fullmatch(r'[0-9a-f]{64}',x))
index=load('index');assert index['schema']=='p58-hash-index-v1' and index['counts']=={'val':150,'held':351,'ai250':250}
for group,n in index['counts'].items():
 records=index['items'][group];assert len(records)==n
 for item in records:
  assert set(item)==({'id_sha256','answer','question'} if group=='ai250' else {'id_sha256','answer'})
  assert digest(item['id_sha256'])
  for k in ('answer','question'):
   if k in item:assert set(item[k])=={'raw','normalized'} and all(digest(v) for v in item[k].values())
overlap=load('overlap');journal=load('journal');assert overlap['run_id']==journal['run_id']==50220089114
assert journal['counts']==index['counts'] and set(overlap['FactButcher'])==set(overlap['X-FACT'])
for candidate,n in [('FactButcher',423),('X-FACT',434)]:
 data=overlap[candidate];assert data['candidate_rows']==n
 for k,v in data.items():assert v is None or (isinstance(v,int) and 0<=v<=n)
for name,obj in [('hash-index',index),('hash-overlap',overlap),('access-journal',journal)]:
 (out/('p58-'+name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
print('P58 receipt validated; counts and SHA256 only, no source inputs opened')
