"""Inventory of published aggregate claims only. No reading of any private dataset."""
from pathlib import Path
import json,hashlib,os
W=Path(__file__).resolve().parents[1]
assert W==Path("F:/Smarty_Chumkov_work/work/w64")
R=Path(os.environ["ROOT_PROJECT"])
C=Path(os.environ["COPYFROM63"])/"work/repo/docs/reports/release37"
PINS={
 "tools/contract37.py":"b54fddf14f679eec81cbfb09dbce41039ce10d86fb44ed6b21ce096be6836dd0",
 "tools/audit37.py":"6689dc6ccade4a4e4d97d766a6be5342554e017cb75b883601707aba856fb67e",
 "tools/exam38.py":"2952434c885e17c2fff82c4bf3bb751f84ba7b3892999925f2ebc020850746fc",
 "tools/freeze_data.py":"dfa6cd3375e57819091d6ca4c97c48931d0987cabfee439fc8726d4551596662",
 "docs/data_registry.md":"9390d10338008305760309a787f7e0a40c945cdab39e3544ffee2f3414aa0820"}
def check(p,s):
 b=p.read_bytes()
 if hashlib.sha256(b).hexdigest()!=s: raise RuntimeError(p.name)
 return b
for rel,h in PINS.items():check(R/rel,h)
check(C/'README.md','4108e4536010e4db64bd5f1089b694779fb00491967779f46bb6ebede30e70f7')
receipt=check(C/'result.json','d970dc2897ce84fff450ffa90156e06918c95a258df58fb2303b51a0d2724456')
assert len(receipt)==4193
info=json.loads(receipt)
facets=(info['data_version'],info['source_rows'],info['predictor_calls'],info['results']['n_pairs'],
        info['qc']['ok'],info['integrity']['ok'],info['ci_acceptance'])
assert facets==('data-v4.1.0',1200,351,351,True,True,False)
print('published metadata only (version, source rows, calls, pairs, QC, integrity, CI)',facets)
dev=json.loads((W/'review/population.json').read_bytes())
for scheme in ('v7','gkf'):
 parts=dev['folds'][scheme]
 assert len(parts)==5 and {key:sum(p[key] for p in parts) for key in dev['measured']}==dev['measured']
 assert [dev['measured'][n] for n in ('pairs','gold','positives','positive_tokens','negative_tokens')]==[551,213,195,7498,13338]
tp,fp,fn,tn=dev['historical']['token_confusion']
assert (tp+fn,fp+tn)==(7396,13440)
print('open denominators',dev['measured'],'historical v7 totals',tp+fn,fp+tn)
