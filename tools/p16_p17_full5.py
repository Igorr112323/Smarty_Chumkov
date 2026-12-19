"""Metric aligned listwise/soft-F1 and BIO Viterbi, own-A/C then T."""
import json,os,sys,time,re,math
from pathlib import Path
import numpy as np
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
from spanver.v7_decoding import _word_scores
PHASE='initial'
NAMES=h.NAMES

def fit(matrix, gold_counts, mode):
 x=np.asarray(matrix['vectors'],dtype=float);q=np.asarray(matrix['qualities'],dtype=float);y=np.asarray(matrix['labels'],dtype=float);off=np.asarray(matrix['pair_offsets'],dtype=int);weights=np.asarray(matrix['weights'],dtype=float)
 assert x.ndim==2 and x.shape[1]==16 and off[0]==0 and off[-1]==len(x) and len(off)==len(gold_counts)+1 and (np.diff(off)>0).all() and np.allclose(y,(q>=.5).astype(float))
 w=weights/weights.sum();mean=(x*w[:,None]).sum(axis=0);std=np.sqrt(((x-mean)**2*w[:,None]).sum(axis=0));std[std<1e-12]=1;z=np.column_stack((np.ones(len(x)),(x-mean)/std));n=len(off)-1
 target=np.where(y>0,q,0.);qsum=np.add.reduceat(target,off[:-1]);target=target/np.repeat(np.where(qsum>0,qsum,1),np.diff(off))
 theta=np.zeros(17);m=np.zeros_like(theta);vv=np.zeros_like(theta);G=sum(gold_counts);assert G>0
 for step in range(1,401):
  logits=np.clip(z@theta,-40,40);exp=np.exp(logits);den=1+np.add.reduceat(exp,off[:-1]);prob=exp/np.repeat(den,np.diff(off))
  if mode=='P16a':grad=(prob-target)/n
  else:
   tp_pair=np.add.reduceat(prob*y,off[:-1]);tp=tp_pair.sum();pred=(1-1/den).sum();D=pred+G
   grad=-2*prob*((y-np.repeat(tp_pair,np.diff(off)))*D-tp*np.repeat(1/den,np.diff(off)))/(D*D)
  g=z.T@grad;g[1:]+=.001*theta[1:];m=.9*m+.1*g;vv=.999*vv+.001*g*g;theta-=.01*(m/(1-.9**step))/(np.sqrt(vv/(1-.999**step))+1e-8)
 assert np.isfinite(theta).all()
 return mean,std,theta

def score(x,head):
 mean,std,theta=head;logits=theta[0]+((np.asarray(x)-mean)/std)@theta[1:];return np.exp(-np.logaddexp(0.,-logits)).tolist()

def select16(rows,features,head):
 cached=[]
 for row in rows:
  x,co=features[row['pair_id']];scores=score(x,head);one=v.p5_predict(row,co,scores,{'threshold':0.,'decoder':v.CONFIGS[0]});top=max((scores[i] for i,c in enumerate(co) if one and c==[one[0]['start'],one[0]['end']]),default=-1.)
  cached.append((top,v.p5_counts(row,one),v.p5_counts(row,[])))
 best=None
 for i,t in enumerate([k/100 for k in range(101)]+[None]):
  tot=[0]*7
  for val,yes,no in cached:
   counts=yes if t is not None and val>=t else no;tot=[a+b for a,b in zip(tot,counts)]
  f,r=v.prior.rates(tot);key=(f,r<=.38,-r,t is None,-i)
  if r<=.4 and (best is None or key>best[0]):best=(key,t,tot,i)
 return best[1:]

def transition(rows):
 counts=np.ones((3,3));counts[0,2]=0
 for row in rows:
  prev=0;old=None
  for match in re.finditer(r'\S+',row['model_output']):
   hits=[i for i,s in enumerate(row['spans']) if match.start()<=s['end'] and match.end()>s['start']];current=hits[0] if hits else None
   state=0 if current is None else (2 if current==old and prev in (1,2) else 1)
   counts[prev,state]+=1;prev=state;old=current
 out=np.full((3,3),-np.inf)
 for i in range(3):
  for j in range(3):
   if counts[i,j]>0:out[i,j]=math.log(counts[i,j]/counts[i].sum())
 return out

def decode17(row,item,trans,bias):
 if bias is None:return []
 offsets,probs=_word_scores(row['model_output'],item);assert offsets and len(offsets)==len(probs)
 dp=np.array([0.,-np.inf,-np.inf]);back=[]
 for prob in probs:
  q=min(max(float(prob),1e-9),1-1e-9);q=1/(1+math.exp(-max(-40,min(40,math.log(q/(1-q))+bias))))
  emission=np.array([math.log(1-q),math.log(q),math.log(q)]);ar=dp[:,None]+trans;prev=np.argmax(ar,axis=0);dp=ar[prev,np.arange(3)]+emission;back.append(prev)
 state=int(np.argmax(dp));path=[]
 for prev in reversed(back):path.append(state);state=int(prev[state])
 path.reverse();out=[];current=None
 for (a,b),state in zip(offsets,path):
  if state==0:
   if current:out.append(current);current=None
  elif state==1:
   if current:out.append(current)
   current={'start':a,'end':b-1}
  elif current:current['end']=b-1
  else:raise ValueError('illegal BIO')
 if current:out.append(current)
 return out

def select17(rows,token,trans):
 best=None
 for i,bias in enumerate([k*.5 for k in range(-8,9)]+[None]):
  total=[0]*7
  for row in rows:
   co=decode17(row,token[row['pair_id']],trans,bias);counts=v.p5_counts(row,co);total=[a+b for a,b in zip(total,counts)]
  f,r=v.prior.rates(total);key=(f,-r,bias is None,-i)
  if r<=.4 and (best is None or key>best[0]):best=(key,bias,total,i)
 return best[1:]

def aggregate(name,folds,choices):
 pooled={}
 for arm in (name,*NAMES):
  c=[sum(x['arms'][arm]['counts'][i] for x in folds) for i in range(7)];pair=[sum(x['arms'][arm]['pair_counts'][i] for x in folds) for i in range(4)];f,r=v.prior.rates(c);pooled[arm]={'counts':c,'pair_counts':pair,'span_f1':f,'token_fpr':r}
 assert sum(x['pairs'] for x in folds)==551 and pooled[name]['counts'][0]+pooled[name]['counts'][2]==213
 assert pooled[NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[NAMES[1]]['counts'][:3]==[70,99,143]
 diff={n:{'span_f1_delta':pooled[name]['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled[name]['token_fpr']-pooled[n]['token_fpr']} for n in NAMES}
 return {'folds':folds,'pooled':pooled,'selected_C_policies':choices,'paired_point_differences':diff}

def wave16(plan):
 global PHASE
 heads=[];choices={'P16a':[],'P16b':[]}
 for fold,(b,spec,a,c,t,ct) in enumerate(plan):
  PHASE='P16_C_'+str(fold);gold=h.subset_gold(a+c);matrix=v.npz_arrays(v.p4_member(b,'A-inner-matrix.npz'),p.AK);order=v.row_order(v.p4_member(b,'A-pair-order.json'));assert a==order
  cf=p.pair_features(b,ct,c);row=[gold[i] for i in c];hs={}
  for name in ('P16a','P16b'):
   head=fit(matrix,[len(gold[i]['spans']) for i in a],name);threshold,counts,index=select16(row,cf,head);hs[name]=(head,threshold);choices[name].append({'fold':fold,'threshold':threshold,'C_counts':counts,'grid_index':index})
  heads.append(hs);del gold,matrix,cf
 PHASE='P16_after_all_C';controls=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'));folds={'P16a':[],'P16b':[]}
 for fold,((b,spec,a,c,t,ct),hs) in enumerate(zip(plan,heads)):
  PHASE='P16_T_'+str(fold);gold=h.subset_gold(t);features=p.pair_features(b,ct,t)
  for name in ('P16a','P16b'):
   head,threshold=hs[name];pred={i:v.p5_predict(gold[i],features[i][1],score(features[i][0],head),{'threshold':threshold,'decoder':v.CONFIGS[0]}) for i in t};arms={name:h.stats(gold,pred,t)}
   for control in NAMES:arms[control]=h.stats(gold,{i:controls[control][i] for i in t},t)
   folds[name].append({'fold':fold,'pairs':len(t),'arms':arms})
 return {n:aggregate(n,folds[n],choices[n]) for n in folds},controls

def wave17(plan,controls):
 global PHASE
 policies=[];choices=[]
 for fold,(b,spec,a,c,t,ct) in enumerate(plan):
  PHASE='P17_C_'+str(fold);gold=h.subset_gold(a+c);_,token,_=h.load_inputs(b,spec,c);trans=transition([gold[i] for i in a]);bias,counts,index=select17([gold[i] for i in c],token,trans)
  policies.append((trans,bias));choices.append({'fold':fold,'bias':bias,'C_counts':counts,'grid_index':index});del gold,token
 folds=[]
 for fold,((b,spec,a,c,t,ct),(trans,bias)) in enumerate(zip(plan,policies)):
  PHASE='P17_T_'+str(fold);gold=h.subset_gold(t);_,token,_=h.load_inputs(b,spec,t);pred={i:decode17(gold[i],token[i],trans,bias) for i in t};arms={'P17':h.stats(gold,pred,t)}
  for control in NAMES:arms[control]=h.stats(gold,{i:controls[control][i] for i in t},t)
  folds.append({'fold':fold,'pairs':len(t),'arms':arms})
 return aggregate('P17',folds,choices)

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 start=time.monotonic();raw=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(raw)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';specs=v.reader.strict_json(raw)['profiles']['frozen-TV0-e6'];plan=[]
 for fold,b in enumerate(v.prior.committed_bindings()[:5]):
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));a=chain['A_fit_ids'];c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));t=chain['outer_target_ids'];ct=chain['refit_A']['predict_ids'];assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(ct)==set(c)|set(t) and len(set(a)|set(c)|set(t))==551;plan.append((b,specs[str(fold)],a,c,t,ct))
 results,controls=wave16(plan);out={'scope':'P16 P17 TRAIN FULL5 adaptive development, no VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],**results,'P17':None};path=Path('out/p16-p17-full5.json');path.parent.mkdir(exist_ok=True,parents=True)
 def saved():path.write_text(json.dumps(out,sort_keys=True,separators=(',',':')))
 def passes(n):x=out[n]['pooled'][n];return x['span_f1']>.372 and x['token_fpr']<=.4
 out['winner']=next((n for n in ('P16a','P16b') if passes(n)),None);saved()
 if not out['winner']:
  out['P17']=wave17(plan,controls)
  if passes('P17'):out['winner']='P17'
 out['elapsed_seconds']=round(time.monotonic()-start,2);saved();PHASE='complete'

if __name__=='__main__':
 try:run()
 except Exception as exc:
  print('P16_P17_FAILED_PHASE='+PHASE+' exception='+type(exc).__name__,flush=True);sys.exit(1)
