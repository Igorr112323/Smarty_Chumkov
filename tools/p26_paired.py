"""One fixed P26/frozen/GBM paired decoder/evaluator shared by C and VAL."""
import p14_p15_full5 as h
import v7_ac_collect as v
from spanver.v7_candidate_stacking import decode_policy

def predictions(row, frozen_scores, gbm_scores, frozen_policy, gbm_policy):
 base=v.p5_predict(row,frozen_scores['coordinates'],frozen_scores['probabilities'],frozen_policy)
 gbm=decode_policy(row['model_output'],gbm_scores,gbm_policy)
 fallback=decode_policy(row['model_output'],gbm_scores,{'threshold':.65,'decoder':gbm_policy['decoder']}) if not base else base
 return {'P26':fallback,'frozen':base,'GBM+small':gbm}

def measure(rows, frozen_scores, gbm_scores, frozen_policy, gbm_policy):
 ids=[r['pair_id'] for r in rows];gold={r['pair_id']:r for r in rows};assert len(set(ids))==len(ids) and set(frozen_scores)==set(gbm_scores)==set(ids)
 outputs={n:{} for n in ('P26','frozen','GBM+small')}
 for row in rows:
  pid=row['pair_id'];one=predictions(row,frozen_scores[pid],gbm_scores[pid],frozen_policy,gbm_policy)
  for n in outputs:outputs[n][pid]=one[n]
 return {n:h.stats(gold,outputs[n],ids) for n in outputs},outputs
