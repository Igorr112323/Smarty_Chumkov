"""P30: only P29 numerical match context for seven explicitly authorised files.

History diff lines are streamed in memory; never publish or write matched values.
Only JSON field names, digit counts, classifications and permitted contact masks
leave the process. No corpus or protected path is accessed.
"""
import json, os, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import p29_classify as p29

PATHS = (
 'data/v7_learning_wave5_verification_receipt.json',
 'docs/reports/v6-next-evidence/v6-next-prepare.json',
 'docs/reports/v6-oof-evidence/human-allocation-proposal.json',
 'docs/reports/v6-oof-evidence/v6-human-proposal.json',
 'docs/reports/v7-evidence/learning-wave2-005/first-train-updates-39.json',
 'docs/reports/v7-evidence/learning-wave2-005/first-train-updates-40.json',
 'docs/reports/v7-evidence/learning-wave3-complete/actual-durable-journals-all80-plus-reused20.json',
)
KEY = re.compile(rb'"([A-Za-z_][A-Za-z0-9_.-]{0,63})"\s*:')
ID = re.compile(r'(^|[_\-.])(id|run|wave|receipt|journal|update)([_\-.]|$)', re.I)
CONTACT = re.compile(r'phone|tel|mobile|contact|сотрудник', re.I)

def label(field, digits, starts):
 # Explicit field semantics take precedence over the number-only fallback.
 if CONTACT.search(field): return 'подтверждённый контакт'
 if ID.search(field): return 'идентификатор'
 if digits != 11: return 'идентификатор'
 if starts in ('7', '8'): return 'подтверждённый контакт'
 return 'идентификатор'

def main():
 if os.environ.get('GITHUB_ACTIONS') != 'true' or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_dispatch':
  raise RuntimeError('CI workflow_dispatch only')
 for path in PATHS:
  if p29.forbidden(path): raise RuntimeError('excluded path in authorized list')
  proc=subprocess.Popen(['git','log','--all','--no-ext-diff','--no-textconv','--format=','--patch','--',path],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
  entries=set(); current={b'+':None,b'-':None,b' ':None}; count=0
  for line in proc.stdout:
   if line.startswith(b'@@'):
    current={b'+':None,b'-':None,b' ':None}; continue
   if not line.startswith((b'+',b'-',b' ')) or line.startswith((b'+++',b'---')): continue
   prefix=line[:1]
   for m in p29.phone.finditer(line):
    if p29.classify('phone',m.group(),line,m.start()) != 'возможно личное': continue
    keys=list(KEY.finditer(line[:m.start()]));key=keys[-1].group(1).decode('ascii') if keys else current[prefix] or current[b' '] or 'поле не определено'
    numeric=''.join(chr(c) for c in m.group() if 48<=c<=57)
    kind=label(key,len(numeric),numeric[:1]);mask=(m.group()[:2].decode('ascii','replace')+'***') if kind=='подтверждённый контакт' else ''
    entries.add((key,len(numeric),kind,mask));count+=1
   keys=list(KEY.finditer(line))
   if keys:
    last=keys[-1].group(1).decode('ascii');current[prefix]=last
    if prefix==b' ':current[b'+']=last;current[b'-']=last
  if proc.wait()!=0: raise RuntimeError('git log failed')
  if not entries: raise RuntimeError('P29 match not reproduced for authorized path')
  result={'path':path,'occurrences':count,'fields':[{'field':key,'digits':digits,'label':kind,**({'mask':mask} if mask else {})} for key,digits,kind,mask in sorted(entries)]}
  print('::notice title=P30-FIELD::'+json.dumps(result,ensure_ascii=True,separators=(',',':')),flush=True)
if __name__=='__main__':main()
