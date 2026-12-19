"""P29 authorized CI-only, exact-path history pattern context; emits no values."""
import json,os,re,subprocess,sys
from pathlib import Path

email=re.compile(rb'(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}(?![A-Za-z0-9.-])')
phone=re.compile(rb'(?<![\d\w])(?:\+7|8)[ -]?\(?\d{3}\)?[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)')

def forbidden(path):
 low=path.lower(); parts=low.split('/')
 return (low.startswith(('dataset/','artifacts/','out/','weights/','models/','data/v6_ai250/')) or
         any(x.startswith(('val-','held-','blind','payload')) for x in parts) or
         any(x in low for x in ('blind-input','raw-payload')))

def classify(kind, value, line, start):
 v=value.lower();l=line.lower(); before=l[max(0,start-1):start]
 if kind=='email':
  if b'pytest.' in v or b'torch.' in v or b'np.' in v:return 'код-false-positive'
  if any(x in v for x in (b'noreply',b'github.com',b'example.',b'arena.ai')):return 'служебное'
  if any(x in l for x in (b'document_text',b'model_output')):return 'текст корпуса'
  return 'возможно личное'
 if before in (b'.', b'0',b'1',b'2',b'3',b'4',b'5',b'6',b'7',b'8',b'9'):
  return 'код-false-positive'
 if any(x in l for x in (b'"sha',b'"digest',b'"run_id',b'"job_id',b'"id"',b'"bytes',b'"size',b'"seed',b'"count',b'"timestamp',b'"duration',b'"time',b'"elapsed',b'"step',b'"fold',b'"loss')):
  return 'код-false-positive'
 if any(x in l for x in (b'document_text',b'model_output')):return 'текст корпуса'
 return 'возможно личное'

def main():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
 previous=json.loads(Path('docs/reports/p28-identity-classification.json').read_text());paths=previous['not_classified_prior_paths'];assert len(paths)==28 and len(set(paths))==28
 results=[]
 for path in paths:
  if forbidden(path):results.append({'path':path,'status':'исключено: denylist','categories':[],'masks':[]});continue
  # A single exact authorized path; commit metadata omitted. Read stream, never save patches.
  cmd=['git','log','--all','--no-ext-diff','--no-textconv','--format=','--patch','--',path]
  proc=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL);cats=set();masks=set();n=0
  for line in proc.stdout:
   if not line.startswith((b'+',b'-',b' ')) or line.startswith((b'+++',b'---')):continue
   for kind,regex in (('email',email),('phone',phone)):
    for m in regex.finditer(line):
     category=classify(kind,m.group(),line,m.start());cats.add(category);n+=1
     if category=='возможно личное':masks.add(m.group()[:2].decode('ascii','replace')+'***')
  if proc.wait()!=0:raise RuntimeError('history scan failed for authorized path')
  results.append({'path':path,'status':'проверено' if n else 'нет совпадений','categories':sorted(cats),'masks':sorted(masks)})
 assert sum(x['status']=='исключено: denylist' for x in results)>=1
 report={'scope':'P29 exactly 28 prior paths; AI250 and any val-/held-/blind/payload paths excluded; history patches in memory only','run_id':os.environ['GITHUB_RUN_ID'],'results':results,'limitations':['pattern heuristics; no identities established','masked prefix only for possible personal matches','excluded paths never opened'],'source_sha':os.environ.get('GITHUB_SHA')}
 Path('out').mkdir(exist_ok=True);Path('out/p29-classification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');
 for r in results:print('::notice title=P29-CLASSIFY::'+json.dumps(r,ensure_ascii=True,separators=(',',':')),flush=True)
if __name__=='__main__':main()
