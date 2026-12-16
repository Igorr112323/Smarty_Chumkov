"""P11 preregistered TRAIN-only teacher experiments; no raw publication."""
import hashlib, io, json, os, re, sys, time, zipfile
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from huggingface_hub import hf_hub_download
import v7_ac_collect as v
from p11_teacher_smoke import MODEL, REV, HASHES

GOLD = v.reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
CTRL = v.reader.Binding(49262227885,'749166a9ae0a29ca1f3b2ee45af86a45306c3669',16737864379,'v7-wave7-targeted-selection-FULL5',7248620,'98ad5e4a0ba299e7253786a67dd76e43bd142dd1de131f3335dce23cee72c291')
AK=('vectors','labels','weights','coordinates','pair_offsets','qualities','exact','answer_labels','answer_lengths')
CK=('vectors','pair_offsets','coordinates','answer_lengths')
PHASE='initial'

def subset_gold(ids):
 raw=v.p4_member(GOLD,'registry/gold-qc.json'); assert v.reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9'
 payload=v.reader.strict_json(raw); wanted=set(ids); selected={r['pair_id']:r for r in payload['items'] if r['pair_id'] in wanted}; del raw,payload
 assert set(selected)==wanted
 return selected

def pair_features(b, order, wanted):
 # Mixed NPZ arrays are deserialized, then immediately filtered; unlike
 # npz_arrays, do not run numeric checks over non-selected T values.
 raw=v.p4_member(b,'C-T-unlabelled-design.npz')
 assert 0 < len(raw) <= v.reader.MAX_MEMBER
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  infos=z.infolist(); assert len(infos)==len(CK) and {i.filename for i in infos}=={k+'.npy' for k in CK}
  assert sum(i.file_size for i in infos)<=v.reader.MAX_TOTAL and all(i.file_size<=v.reader.MAX_MEMBER and not i.flag_bits & 65 and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) for i in infos)
 indices={pid:i for i,pid in enumerate(order)};assert len(indices)==len(order) and set(wanted)<=set(indices)
 with np.load(io.BytesIO(raw),allow_pickle=False) as z:
  assert set(z.files)==set(CK)
  offsets=z['pair_offsets'];assert len(offsets)==len(order)+1
  ranges={pid:(int(offsets[indices[pid]]),int(offsets[indices[pid]+1])) for pid in wanted}
  vectors=z['vectors'];selected_vectors={pid:vectors[lo:hi].copy() for pid,(lo,hi) in ranges.items()};del vectors
  coords=z['coordinates'];selected_coords={pid:coords[lo:hi].copy() for pid,(lo,hi) in ranges.items()};del coords
 del raw
 assert all(np.isfinite(x).all() for x in (*selected_vectors.values(),*selected_coords.values()))
 return {pid:(selected_vectors[pid],selected_coords[pid].tolist()) for pid in wanted}

def split(s): return [x.strip() for x in re.split(r'(?<=[.!?])\s+|\n+',s) if x.strip()]
def terms(s): return set(re.findall(r'[^\W_]+',s.lower().replace('ё','е'),flags=re.UNICODE))

class Teacher:
 def __init__(self):
  paths={k:Path(hf_hub_download(MODEL,k,revision=REV)) for k in [*HASHES,'LICENSE','NOTICE']}
  for k,h in HASHES.items(): assert hashlib.sha256(paths[k].read_bytes()).hexdigest()==h
  assert 'Apache License' in paths['LICENSE'].read_text() and 'Version 2.0' in paths['LICENSE'].read_text()
  self.tok=Tokenizer.from_file(str(paths['tokenizer.json'])); self.tok.enable_truncation(max_length=256); self.tok.enable_padding()
  opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
  self.session=ort.InferenceSession(str(paths['onnx/model_quantized.onnx']),sess_options=opt,providers=['CPUExecutionProvider']);self.cache={}
 def score(self,row,coords):
  answer=row['model_output']; docs=split(row['document_text']) or ['']; sentences=[]
  for match in re.finditer(r'[^.!?\n]+(?:[.!?]+|$)',answer): sentences.append((match.start(),match.end(),match.group().strip()))
  result=[]
  for a,b in coords:
   a,b=int(a),int(b); candidate=answer[a:b+1]; words=terms(candidate)
   premise=max(docs,key=lambda x:len(terms(x)&words)/max(1,len(words)))
   hypothesis=next((s for start,end,s in sentences if start<=a<end),candidate)
   key=(premise,hypothesis)
   if key not in self.cache:
    enc=self.tok.encode(*key); vals={'input_ids':np.asarray([enc.ids],dtype=np.int64),'attention_mask':np.asarray([enc.attention_mask],dtype=np.int64),'token_type_ids':np.asarray([enc.type_ids],dtype=np.int64)}
    logits=self.session.run(None,{i.name:vals[i.name] for i in self.session.get_inputs()})[0][0];prob=np.exp(logits-np.max(logits));prob/=prob.sum();self.cache[key]=1-float(prob[1])
   result.append(self.cache[key])
  return np.asarray(result)

def fit(x,y,weights):
 w=np.asarray(weights,dtype=float);w/=w.sum();mean=(x*w[:,None]).sum(axis=0);std=np.sqrt(((x-mean)**2*w[:,None]).sum(axis=0));std[std<1e-12]=1
 z=np.column_stack((np.ones(len(x)),(x-mean)/std));coef=np.zeros(z.shape[1]);m=np.zeros_like(coef);q=np.zeros_like(coef)
 for step in range(1,401):
  p=np.exp(-np.logaddexp(0.,-z@coef));g=z.T@(w*(p-y));g[1:]+=.001*coef[1:];m=.9*m+.1*g;q=.999*q+.001*g*g;coef-=.01*(m/(1-.9**step))/(np.sqrt(q/(1-.999**step))+1e-8)
 return mean,std,coef

def score(x,head):
 mean,std,coef=head;z=(x-mean)/std;return np.exp(-np.logaddexp(0.,-(coef[0]+z@coef[1:]))).tolist()

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 assert os.environ.get('SPANVER_ACCEPTANCE','')==''
 PHASE='teacher_load';teacher=Teacher();pre=[];choices=[];started=time.monotonic()
 for fold,b in enumerate(v.prior.committed_bindings()[:5]):
  PHASE='A_C_fold_'+str(fold)
  a=v.row_order(v.p4_member(b,'A-pair-order.json'));c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));t=chain['outer_target_ids'];ct=chain['refit_A']['predict_ids']
  assert a==chain['A_fit_ids'] and c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(ct)==set(c)|set(t) and len(set(a)|set(c)|set(t))==551
  gold=subset_gold(a+c);matrix=v.npz_arrays(v.p4_member(b,'A-inner-matrix.npz'),AK);cf=pair_features(b,ct,c)
  off=matrix['pair_offsets'];ts=np.concatenate([teacher.score(gold[pid],matrix['coordinates'][int(off[i]):int(off[i+1])]) for i,pid in enumerate(a)])
  vec=np.asarray(matrix['vectors'],dtype=float);assert vec.shape==(len(ts),16)
  heads={'P11a':fit(np.column_stack((vec,ts)),np.asarray(matrix['labels'],dtype=float),matrix['weights']),'P11b':fit(vec,ts,matrix['weights'])}
  cs={'P11a':{},'P11b':{}}
  for pid in c:
   x,co=cf[pid]; teacher_values=teacher.score(gold[pid],co)
   cs['P11a'][pid]=(co,score(np.column_stack((x,teacher_values)),heads['P11a']))
   cs['P11b'][pid]=(co,score(x,heads['P11b']))
  policies={}
  for arm in cs:
   policy,counts,index=v.p8_choose([gold[pid] for pid in c],cs[arm]);policies[arm]=policy
   choices.append({'fold':fold,'arm':arm,'threshold':policy['threshold'],'C_counts':counts,'grid_index':index,'A_pairs':len(a),'A_candidates':len(ts)})
  pre.append((b,t,ct,heads,policies));del gold,matrix,cf,cs,ts,vec
 PHASE='after_all_C_frozen'
 controls=v.reader.strict_json(v.p4_member(CTRL,'OOF-predictions.json')); names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[]
 for fold,(b,t,ct,heads,policies) in enumerate(pre):
  PHASE='T_fold_'+str(fold);gold=subset_gold(t);features=pair_features(b,ct,t);pred={'P11a':{},'P11b':{}}
  for pid in t:
   x,co=features[pid];nli=teacher.score(gold[pid],co)
   for arm in pred:
    xx=np.column_stack((x,nli)) if arm=='P11a' else x
    pred[arm][pid]=v.p5_predict(gold[pid],co,score(xx,heads[arm]),policies[arm])
  pred.update({name:{pid:controls[name][pid] for pid in t} for name in names}); values={}
  for name,outputs in pred.items():
   arr=[v.p5_counts(gold[pid],outputs[pid]) for pid in t];total=[sum(x[i] for x in arr) for i in range(7)]
   pair=[sum(bool(gold[pid]['spans']) and bool(outputs[pid]) for pid in t),sum(not gold[pid]['spans'] and bool(outputs[pid]) for pid in t),sum(bool(gold[pid]['spans']) and not outputs[pid] for pid in t),sum(not gold[pid]['spans'] and not outputs[pid] for pid in t)]
   f1,fpr=v.prior.rates(total);values[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
  folds.append({'fold':fold,'pairs':len(t),'arms':values});del gold,features,pred
 pooled={}
 for name in ('P11a','P11b',*names):
  total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)];pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)];f1,fpr=v.prior.rates(total);pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert sum(r['pairs'] for r in folds)==551 and all(sum(pooled[k]['counts'][i] for i in (0,2))==213 for k in ('P11a','P11b')) and pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143]
 diff={arm:{name:{'span_f1_delta':pooled[arm]['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled[arm]['token_fpr']-pooled[name]['token_fpr']} for name in names} for arm in ('P11a','P11b')}
 out={'scope':'P11 TRAIN FULL5 adaptive development, no VAL/held','head_sha':os.environ['GITHUB_SHA'],'run_id':int(os.environ['GITHUB_RUN_ID']),'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':choices,'fits':10,'elapsed_seconds':round(time.monotonic()-started,2),'unique_teacher_pairs':len(teacher.cache)}
 Path('out/p11-full5.json').parent.mkdir(parents=True,exist_ok=True);Path('out/p11-full5.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')))
 PHASE='complete'

if __name__=='__main__':
 try: run()
 except Exception:
  print('P11_FAILED_PHASE='+PHASE,flush=True);sys.exit(1)
