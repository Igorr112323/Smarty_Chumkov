"""P27 saved A-inner-OOF head fitting, C lock, then separate fixed T evaluation."""
import gzip,hashlib,io,json,math,os,statistics,sys
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
import p24a_full5 as a
import p25_fallback as prior
from spanver import v7_candidate_stacking as native
from spanver.exact_forests import compile_forest
from tools.train_detector_ranker import export
PHASE='initial'
SEEDS=(20261203,20261217,20261229)
STRONG={'max_iter':240,'max_leaf_nodes':15,'min_samples_leaf':10,'l2_regularization':.5,'learning_rate':.05,'early_stopping':False}
REG={**STRONG,'max_iter':120,'max_leaf_nodes':7,'l2_regularization':4.0}
ARMS=('seed-bag','regularized')
GRID=[round(i*.05,2) for i in range(21)]+[None]

def fit(spec):
 binding=h.bind(spec['emissions_artifact']);raw=v.p4_member(binding,'stronger-A-inner-meta-matrix.npz');msha=v.reader.sha(raw)
 with np.load(io.BytesIO(raw),allow_pickle=False) as z:
  x,y,w=z['vectors'],z['labels'],z['weights'];offset=z['pair_offsets']
  assert x.ndim==2 and x.shape[1]==16 and len(x)==len(y)==len(w) and np.isfinite(x).all() and np.isfinite(w).all() and set(np.unique(y))=={0,1} and offset[0]==0 and offset[-1]==len(y) and np.all(np.diff(offset)>0)
  heads={};fits={}
  for name,params in [('seed-'+str(s),{**STRONG,'random_state':s}) for s in SEEDS]+[('regularized',{**REG,'random_state':SEEDS[0]})]:
   model=HistGradientBoostingClassifier(**params).fit(x,y,sample_weight=w);forest=export(model);forest['n_features']=x.shape[1];predict=compile_forest(forest)
   # Exact fitted/exported parity, as in native.fit_meta, on bounded deterministic rows.
   idx=np.unique(np.linspace(0,len(x)-1,min(len(x),512),dtype=int));difference=max(abs(u-predict(vec)) for u,vec in zip(model.predict_proba(x[idx])[:,1],x[idx]));assert difference<1e-10
   heads[name]=forest;fits[name]={'parameters':params,'iterations':int(model.n_iter_),'portable_parity_max_abs':float(difference)}
  return heads,{'A_member_sha256':msha,'A_pairs':len(offset)-1,'A_candidates':len(y),'heads':fits}

def selected(spec,ids):
 # Whole mixed member is deserialized, but IDs immediately gate all nested values.
 raw=v.p4_member(h.bind(spec['emissions_artifact']),spec['emissions_file']);sha=v.reader.sha(raw);body=json.loads(raw);out={name:{pid:body[name][pid] for pid in ids} for name in ('DL','lexical_native_only',spec['score_source'])};dropped={name:sum(pid not in set(ids) for pid in body[name]) for name in out};del raw,body
 for name in out:
  assert set(out[name])==set(ids)
  for val in out[name].values():assert all(math.isfinite(float(q)) and 0<=q<=1 for q in val['probabilities'])
 return out,sha,dropped

def scores(rows,source,heads,spec):
 predictions={n:compile_forest(vv) for n,vv in heads.items()};out={k:{} for k in ARMS};diff=0.;seed_diff=0.
 for row in rows:
  pid=row['pair_id'];lex=source['lexical_native_only'][pid];mat=native.candidate_features(row,source['DL'][pid],lex,include_DL=True);native_out=source[spec['score_source']][pid];assert native_out['coordinates']==lex['coordinates'];values={n:[float(fn(vec)) for vec in mat] for n,fn in predictions.items()};orig=values['seed-'+str(SEEDS[0])];assert len(orig)==len(native_out['probabilities']);diff=max(diff,max((abs(q-r) for q,r in zip(orig,native_out['probabilities'])),default=0.));seed_diff=max(seed_diff,max((max(vals)-min(vals) for vals in zip(*(values['seed-'+str(s)] for s in SEEDS))),default=0.))
  out['seed-bag'][pid]={'coordinates':lex['coordinates'],'probabilities':[sum(vals)/3 for vals in zip(*(values['seed-'+str(s)] for s in SEEDS))]};out['regularized'][pid]={'coordinates':lex['coordinates'],'probabilities':values['regularized']}
 assert diff<1e-10
 return out,diff,seed_diff

def preds(gold,ids,scored,pol):return {pid:v.p5_predict(gold[pid],scored[pid]['coordinates'],scored[pid]['probabilities'],pol) for pid in ids}

def choice(gold,ids,scored,dec):
 rows=[]
 for th in GRID:
  pol={'threshold':th,'decoder':dec};result=h.stats(gold,preds(gold,ids,scored,pol),ids);rows.append({'threshold':th,**result})
 eligible=[r for r in rows if r['token_fpr']<=.4];assert eligible
 best=max(eligible,key=lambda r:(r['span_f1'],-r['token_fpr'],r['threshold'] is None,r['threshold'] if r['threshold'] is not None else 2.))
 return {'threshold':best['threshold'],'decoder':dec},rows

def c_run(plan):
 global PHASE
 folds=[];bundle=[];journals=[];can=a.canary()
 for f,e in enumerate(plan):
  cids,tids,spec,policy,*_=e;PHASE='A_fit_'+str(f);heads,fitreceipt=fit(spec);PHASE='C_filter_'+str(f);picked,source_sha,dropped=selected(spec,cids);gold=h.subset_gold(cids);assert all(q==len(tids) for q in dropped.values());scored,parity,diversity=scores([gold[i] for i in cids],picked,heads,spec);bagpolicy=policy;regpolicy,grid=choice(gold,cids,scored['regularized'],policy['decoder']);policies={'seed-bag':bagpolicy,'regularized':regpolicy};arms={n:h.stats(gold,preds(gold,cids,scored[n],policies[n]),cids) for n in ARMS};baseline=h.stats(gold,preds(gold,cids,picked[spec['score_source']],policy),cids)
  folds.append({'fold':f,'pairs':len(cids),'policies':policies,'arms':arms,'frozen_baseline':baseline,'regularized_threshold_grid':grid,'original_seed_max_abs_diff_vs_saved':parity,'seed_probability_max_range':diversity,'fit':fitreceipt});bundle.append({'fold':f,'heads':heads,'policies':policies,'source_member_sha256':source_sha});journals.append({'fold':f,'C_pairs':len(cids),'dropped_T_by_source':dropped,'source_member_sha256':source_sha,'A_matrix_sha256':fitreceipt['A_member_sha256']});print('P27_C_LOCKED',f,flush=True)
 pooled={}
 for name in ARMS:
  counts=[sum(f['arms'][name]['counts'][i] for f in folds) for i in range(7)];pairs=[sum(f['arms'][name]['pair_counts'][i] for f in folds) for i in range(4)];f1,fpr=v.prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pairs,'span_f1':f1,'token_fpr':fpr}
 assert sum(f['pairs'] for f in folds)==551 and [sum(f['frozen_baseline']['counts'][j] for f in folds) for j in range(7)]==[68,93,145,4067,4463,3329,8977]
 raw=json.dumps({'schema':'P27-fitted-heads-and-C-locked-policies-v1','folds':bundle},sort_keys=True,separators=(',',':')).encode();Path('out').mkdir(exist_ok=True)
 with open('out/p27-heads-policies.json.gz','wb') as target:
  with gzip.GzipFile(fileobj=target,mode='wb',filename='',mtime=0) as z:z.write(raw)
 hs=hashlib.sha256(Path('out/p27-heads-policies.json.gz').read_bytes()).hexdigest();result={'scope':'P27 A-only head fit and own-C selection; no T/VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':folds,'pooled':pooled,'heads_sha256':hs,'canary':can,'journal':journals};Path('out/p27-c-selection.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')));PHASE='complete'

def t_run(plan):
 global PHASE
 c=json.loads(Path('docs/reports/p27-c-selection.json').read_text());raw=Path('docs/reports/p27-heads-policies.json.gz').read_bytes();assert hashlib.sha256(raw).hexdigest()==c['heads_sha256'];bundle=json.loads(gzip.decompress(raw));assert bundle['schema']=='P27-fitted-heads-and-C-locked-policies-v1' and len(bundle['folds'])==len(c['folds'])==5
 # All C choices and heads are already frozen before any T value access.
 folds=[];journals=[]
 for f,e in enumerate(plan):
  cids,tids,spec,policy,*_=e;PHASE='T_filter_'+str(f);fixed=bundle['folds'][f];assert fixed['fold']==f and fixed['policies']==c['folds'][f]['policies'];source,sha,dropped=selected(spec,tids);assert sha==fixed['source_member_sha256'] and all(x==len(cids) for x in dropped.values());gold=h.subset_gold(tids);scored,parity,diversity=scores([gold[i] for i in tids],source,fixed['heads'],spec);arms={n:h.stats(gold,preds(gold,tids,scored[n],fixed['policies'][n]),tids) for n in ARMS};controls,ctrlsha=a.filtered_controls(tids)
  for n in h.NAMES:arms[n]=h.stats(gold,controls[n],tids)
  original=h.stats(gold,preds(gold,tids,source[spec['score_source']],policy),tids);assert original==arms[h.NAMES[0]]
  folds.append({'fold':f,'pairs':len(tids),'arms':arms,'seed_probability_max_range':diversity,'original_seed_max_abs_diff_vs_saved':parity});journals.append({**c['journal'][f],'T_pairs':len(tids),'T_filter_dropped_C':dropped,'controls_member_sha256':ctrlsha});print('P27_T',f,flush=True)
 pooled={};disp={}
 for name in (*ARMS,*h.NAMES):
  counts=[sum(f['arms'][name]['counts'][j] for f in folds) for j in range(7)];pair=[sum(f['arms'][name]['pair_counts'][j] for f in folds) for j in range(4)];f1,fpr=v.prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr};vals=[f['arms'][name]['span_f1'] for f in folds];disp[name]={'fold_span_f1':vals,'mean':statistics.mean(vals),'population_sd':statistics.pstdev(vals),'population_variance':statistics.pvariance(vals)}
 assert sum(f['pairs'] for f in folds)==551 and all(pooled[n]['counts'][0]+pooled[n]['counts'][2]==213 for n in ARMS) and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts']==[70,99,143,4211,4136,3185,9304]
 delta={n:{ref:{'span_f1_delta':pooled[n]['span_f1']-pooled[ref]['span_f1'],'token_fpr_delta':pooled[n]['token_fpr']-pooled[ref]['token_fpr']} for ref in h.NAMES} for n in ARMS};out={'scope':'P27 fixed C-selected adaptive TRAIN FULL5; no VAL or held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':folds,'pooled':pooled,'dispersion':disp,'paired_point_differences':delta,'winners':[n for n in ARMS if pooled[n]['span_f1']>.372 and pooled[n]['token_fpr']<=.4]};journal={'run_id':out['run_id'],'C_selection_sha256':hashlib.sha256(Path('docs/reports/p27-c-selection.json').read_bytes()).hexdigest(),'heads_sha256':c['heads_sha256'],'canary':a.canary(),'all_C_policies_fixed_before_T':True,'folds':journals,'VAL_opened':False,'held_opened':False};Path('out').mkdir(exist_ok=True);Path('out/p27-full5.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));Path('out/p27-access-journal.json').write_text(json.dumps(journal,sort_keys=True,separators=(',',':')));PHASE='complete'

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE');mode=sys.argv[1];assert mode in ('C','T');PHASE='setup';plan=prior.setup();c_run(plan) if mode=='C' else t_run(plan)
if __name__=='__main__':
 try:run()
 except Exception as e:
  Path('out').mkdir(exist_ok=True);Path('out/p27-phase.json').write_text(json.dumps({'phase':PHASE,'error_type':type(e).__name__,'message':str(e)[:160]}));print('P27_FAILED',PHASE,type(e).__name__,str(e)[:160],flush=True);sys.exit(1)
