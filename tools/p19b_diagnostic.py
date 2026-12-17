"""Own-C-only diagnostic for existing preregistered P19 judge. Aggregate only."""
import json,os,sys
from pathlib import Path
import p19_batched_full5 as p
import p14_p15_full5 as h

def part(fold,shard):
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 c,_,spec=p.setup(fold);ids=c[shard::8];gold=h.subset_gold(ids);source=p.sources(spec,ids);model=p.provision()
 out={'fold':fold,'shard':shard,'pairs':len(ids),'no_candidates':0,'judge_requests':0,'invalid':0,'truncated':0,'score_hist':{'positive':{'0.1':0,'0.5':0,'0.9':0},'negative':{'0.1':0,'0.5':0,'0.9':0}},'pairs_by_class':{'positive':0,'negative':0}}
 for i in ids:
  cls='positive' if gold[i]['spans'] else 'negative';out['pairs_by_class'][cls]+=1
  coords,scores,invalid,trunc=p.judge(model,gold[i],source[i]);out['truncated']+=int(trunc)
  if not coords:out['no_candidates']+=1;continue
  out['judge_requests']+=1;out['invalid']+=int(invalid)
  for score in scores:out['score_hist'][cls][str(score)]+=1
 Path('out/p19b').mkdir(parents=True,exist_ok=True);Path(f'out/p19b/C-{fold}-{shard}.json').write_text(json.dumps(out,sort_keys=True))

def aggregate():
 data=[json.loads(Path(f'out/p19b/C-{f}-{s}.json').read_text()) for f in range(5) for s in range(8)];folds=[]
 for f in range(5):
  rows=[x for x in data if x['fold']==f];out={'fold':f}
  for key in ('pairs','no_candidates','judge_requests','invalid','truncated'):out[key]=sum(x[key] for x in rows)
  out['pairs_by_class']={c:sum(x['pairs_by_class'][c] for x in rows) for c in ('positive','negative')}
  out['score_hist']={c:{k:sum(x['score_hist'][c][k] for x in rows) for k in ('0.1','0.5','0.9')} for c in ('positive','negative')};folds.append(out)
 Path('out/p19b-diagnostic.json').write_text(json.dumps({'scope':'adaptive C diagnostic, rerun nonblind, not original stored scores','run_id':os.environ['GITHUB_RUN_ID'],'folds':folds},sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 if sys.argv[1]=='aggregate':aggregate()
 else:part(int(sys.argv[1]),int(sys.argv[2]))
