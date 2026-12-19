"""P24-A fixed C choices -> one target FULL5, strict C/T filtering and journal."""
import hashlib,json,math,os,sys
from pathlib import Path
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
import p24_snap_c as snap
PHASE='initial'
C_SHA='80cfea8259ebd8a83c68ac7d6aa2b6c67d265a60116304a3bdb180c378387f8a'
SNAP_SHA='b6da99701e610dbca10dc93da50a1dbe3892e4d6c5ddfb375894c6c39c61f553'
GOLD_SHA='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9'
EXPECTED=['identity','shrink','identity','identity','identity']

class ProtectedRow(dict):
 def __getitem__(self,key):
  if key!='pair_id':raise AssertionError('canary protected non-selected row value')
  return super().__getitem__(key)
 def get(self,key,*args):
  if key!='pair_id':raise AssertionError('canary protected non-selected row field')
  return super().get(key,*args)
class ProtectedEmissions(dict):
 def __getitem__(self,key):
  if key=='nonselected':raise AssertionError('canary protected non-selected emission')
  return super().__getitem__(key)

def canary():
 rows=[{'pair_id':'selected','spans':[]},ProtectedRow(pair_id='nonselected')];emit=ProtectedEmissions({'selected':{'coordinates':[],'probabilities':[]},'nonselected':object()});out=v.p4_filter_c(rows,emit,['selected']);assert out['C_pairs']==1 and out['emission_records_dropped']==1 and out['gold_records_dropped']==1
 assert v.p4_c_row(out,['selected'],'selected')[0]['spans']==[]
 try:v.p4_c_row(out,['selected'],'nonselected')
 except ValueError:pass
 else:raise AssertionError('canary rejected-nonselected check')
 assert 'nonselected' not in json.dumps(out,default=str)
 return {'result':'passed','protected_gold_field_and_emission_values':'not accessed','direct_nonselected_row':'rejected'}

def member_selected(spec,ids):
 # Deserialize untrusted mixed JSON; next operation is ID-only selection.
 data=v.p4_member(h.bind(spec['emissions_artifact']),spec['emissions_file']);sha=v.reader.sha(data);body=json.loads(data);emissions=body[spec['score_source']]
 goldraw=v.p4_member(p.GOLD,'registry/gold-qc.json');assert v.reader.sha(goldraw)==GOLD_SHA;gold=json.loads(goldraw)
 picked=v.p4_filter_c(gold['items'],emissions,ids);del data,body,emissions,goldraw,gold
 for pid in ids:
  row,src=v.p4_c_row(picked,ids,pid);assert len(src['coordinates'])==len(src['probabilities']) and all(math.isfinite(float(s)) and 0<=float(s)<=1 for s in src['probabilities']);assert isinstance(row['spans'],list)
 return picked,sha

def fixed():
 raw=Path('docs/reports/p24-snap-c.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==C_SHA;assert hashlib.sha256(Path('tools/p24_snap_c.py').read_bytes()).hexdigest()==SNAP_SHA;c=json.loads(raw);assert c['run_id']==50125032405 and [f['fold'] for f in c['folds']]==list(range(5));modes=[f['selected'] for f in c['folds']];assert modes==EXPECTED
 cfg=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';specs=v.reader.strict_json(cfg)['profiles']['frozen-TV0-e6'];plan=[]
 for f,b in enumerate(v.prior.committed_bindings()[:5]):
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));cids=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));tids=chain['outer_target_ids'];assert cids==chain['C_calibration_ids'] and not set(cids)&set(tids)
  name=f'folds/{f}/original-frozen-policy.json';meta,_=v.reader.read_bound(v.prior.committed_bindings()[5],(name,));orig=v.reader.strict_json(meta[name]);policy={k:orig[k] for k in ('threshold','decoder')};plan.append((cids,tids,specs[str(f)],policy,modes[f]))
 return c,plan

def filtered_controls(tids):
 raw=v.p4_member(p.CTRL,'OOF-predictions.json');sha=v.reader.sha(raw);payload=json.loads(raw);out={name:{pid:payload[name][pid] for pid in tids} for name in h.NAMES};del payload,raw
 assert all(set(out[name])==set(tids) for name in h.NAMES);return out,sha

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 PHASE='mechanical_canary';canary_result=canary();PHASE='fixed_C_policies';c,plan=fixed();journals=[]
 for f,(cids,tids,spec,policy,mode) in enumerate(plan):
  PHASE='C_filter_'+str(f);picked,sha=member_selected(spec,cids);total=[0]*7
  for pid in cids:
   row,src=v.p4_c_row(picked,cids,pid);pred=v.p5_predict(row,src['coordinates'],src['probabilities'],policy);res=snap.snap(row,pred,mode);total=[a+b for a,b in zip(total,v.p5_counts(row,res))]
  assert total==c['folds'][f]['choices'][mode]['counts'] and picked['emission_records_dropped']==len(tids)
  journals.append({'fold':f,'member_sha256':sha,'gold_member_sha256':GOLD_SHA,'C_pairs':picked['C_pairs'],'dropped_T_emission_records':picked['emission_records_dropped'],'non_C_gold_dropped':picked['gold_records_dropped'],'selected_policy':mode,'C_selected_counts':total});del picked
 # Barrier: target values/coordinates/gold must not be examined before this point.
 PHASE='all_five_C_fixed_before_T';assert len(journals)==5 and sum(x['C_pairs'] for x in journals)==551
 folds=[]
 for f,(cids,tids,spec,policy,mode) in enumerate(plan):
  PHASE='T_filter_'+str(f);picked,sha=member_selected(spec,tids);assert sha==journals[f]['member_sha256'] and picked['emission_records_dropped']==len(cids);gold=picked['gold'];native=picked['emissions'];controls,control_sha=filtered_controls(tids);pred={};frozen={};changed=0
  for pid in tids:
   row,src=v.p4_c_row(picked,tids,pid);base=v.p5_predict(row,src['coordinates'],src['probabilities'],policy);expected=controls[h.NAMES[0]][pid];assert [(x['start'],x['end']) for x in base]==[(x['start'],x['end']) for x in expected]
   frozen[pid]=base;pred[pid]=snap.snap(row,base,mode);changed+=sum((x['start'],x['end'])!=(y['start'],y['end']) for x,y in zip(base,pred[pid]))
  arms={'P24-A':h.stats(gold,pred,tids)}
  for name in h.NAMES:arms[name]=h.stats(gold,controls[name],tids)
  folds.append({'fold':f,'pairs':len(tids),'selected_policy':mode,'changed_spans':changed,'arms':arms});journals[f].update({'T_pairs':len(tids),'T_filter_dropped_C_emission_records':picked['emission_records_dropped'],'T_filter_dropped_non_T_gold':picked['gold_records_dropped'],'controls_member_sha256':control_sha});del picked,gold,native,controls,pred,frozen
 pooled={}
 for name in ('P24-A',*h.NAMES):
  counts=[sum(f['arms'][name]['counts'][j] for f in folds) for j in range(7)];pair=[sum(f['arms'][name]['pair_counts'][j] for f in folds) for j in range(4)];f1,fpr=v.prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert sum(f['pairs'] for f in folds)==551 and pooled['P24-A']['counts'][0]+pooled['P24-A']['counts'][2]==213 and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts']==[70,99,143,4211,4136,3185,9304]
 diff={n:{'span_f1_delta':pooled['P24-A']['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled['P24-A']['token_fpr']-pooled[n]['token_fpr']} for n in h.NAMES}
 out={'scope':'P24-A fixed C policy TRAIN FULL5 adaptive nonblind; no VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':folds,'pooled':pooled,'paired_point_differences':diff,'winner':pooled['P24-A']['span_f1']>.372 and pooled['P24-A']['token_fpr']<=.4};journal={'run_id':out['run_id'],'head_sha':out['head_sha'],'canary':canary_result,'C_policies_sha256':C_SHA,'snap_implementation_sha256':SNAP_SHA,'all_C_policies_locked_before_T':True,'folds':journals,'T_VAL_held_scope':'authorized T only; no VAL or held'}
 Path('out').mkdir(exist_ok=True);Path('out/p24a-full5.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));Path('out/p24a-access-journal.json').write_text(json.dumps(journal,sort_keys=True,separators=(',',':')));PHASE='complete'
if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p24a-phase.json').write_text(json.dumps({'phase':PHASE,'error_type':type(exc).__name__}));print('P24A_FAILED_PHASE='+PHASE+' error='+type(exc).__name__,flush=True);sys.exit(1)
