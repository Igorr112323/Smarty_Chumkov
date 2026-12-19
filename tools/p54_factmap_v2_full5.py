"""One frozen rules-only pass over historical five TRAIN targets; aggregates only.

Downloads strictly source-bound TRAIN artifact and executed-DAG membership; never
opens VAL/HELD or mixed caches. The output excludes texts, IDs and predictions.
"""
import base64, hashlib, json, os
from pathlib import Path
from spanver.factmap_v2 import detect
from tools import v7_ac_collect as v
from tools import v7_ac_evidence_reader as r

ROOT=Path(__file__).resolve().parent.parent

def member(binding,name):
    # Retry only transport before evaluation, not a scored run.
    import time
    for n in range(4):
        try:return v.p4_member(binding,name)
        except r.AccessBlocked:
            if n==3:raise
            print('P54 transport retry',n+1,flush=True);time.sleep(2**n)

def rates(c):
    tp,fp,fn,tn=c
    return {'precision':tp/(tp+fp) if tp+fp else None,'recall':tp/(tp+fn) if tp+fn else None,
      'f1':2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,
      'fpr':fp/(fp+tn) if tn is not None and fp+tn else None}

def main():
    assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('GITHUB_EVENT_NAME')=='workflow_dispatch'
    assert os.getenv('GITHUB_RUN_ATTEMPT')=='1'
    prior=r.strict_json((ROOT/'docs/reports/v7-evidence/p1-span-mechanism-diagnostic.json').read_bytes())
    assert r.file_sha(ROOT/'docs/reports/v7-evidence/p1-span-mechanism-diagnostic.json')=='e04ef68cf1752aa11b1867358d18f6514823a35bf14c491783ab3b6e1c86f144'
    all_art=prior['native_artifact_lineage_metadata_NOT_consumed_payloads']; folds=[];seen=set();journal=[]
    for fold in range(5):
        name='v7-wave7-selection-fold-'+str(fold);matches=[a for a in all_art if a['name']==name];assert len(matches)==1
        a=matches[0];binding=r.Binding(r.W7_RUN,r.W7_SHA,a['id'],name,a['size_in_bytes'],a['digest'].removeprefix('sha256:'))
        raw=member(binding,'executed-DAG.json');dag=r.strict_json(raw);ids=dag['outer_target_ids'];ownc=dag['C_calibration_ids'];fit=dag['A_fit_ids']
        assert len(ids)==len(set(ids)) and not(set(ids)&set(ownc) or set(ids)&set(fit) or set(ownc)&set(fit))
        assert len(set(ids)|set(ownc)|set(fit))==551 and not seen.intersection(ids)
        seen.update(ids);folds.append(ids);journal.append({'fold':fold,'artifact_id':a['id'],'member':'executed-DAG.json','member_sha256':r.sha(raw),'target_pairs':len(ids)})
    assert len(seen)==551
    gold=r.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    raw=member(gold,'registry/gold-qc.json');assert r.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9'
    payload=r.strict_json(raw); selected={row['pair_id']:row for row in payload['items'] if row['pair_id'] in seen};del raw,payload
    assert len(selected)==551 and set(selected)==seen and sum(len(x['spans']) for x in selected.values())==213
    results=[]
    for fold,ids in enumerate(folds):
        counts=[0]*7;pair=[0]*4
        for pid in ids:
            row=selected[pid];pred=detect(row['document_text'],row['model_output'])
            one=v.p5_counts(row,pred);counts=[a+b for a,b in zip(counts,one)]
            g=bool(row['spans']);p=bool(pred);idx=0 if g and p else 1 if not g and p else 2 if g else 3;pair[idx]+=1
        results.append({'fold':fold,'pairs':len(ids),'span':counts[:3]+[None],'token':counts[3:],'answer':pair})
    pooled={k:[sum(x[k][i] for x in results) if not (k=='span' and i==3) else None for i in range(4)] for k in ('token','answer','span')}
    out={'scope':'external OOF on TRAIN, fact-map v2, iteration 2 adaptive after v1 results, not blind; fixed rules, no training or calibration',
      'run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':results,
      'pooled':pooled,'metrics':{k:rates(x) for k,x in pooled.items()},'source_journal':journal,
      'gold_artifact_id':15981936605,'gold_member_sha256':'346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9',
      'val_held_access':'not opened','target_pairs':551,'gold_spans':213}
    path=ROOT/'out/p54-factmap-v2-full5.json';path.parent.mkdir(exist_ok=True);data=json.dumps(out,sort_keys=True,separators=(',',':'));path.write_text(data+'\n')
    print('::notice title=P54_MATRIX_BASE64::'+base64.b64encode(data.encode()).decode(),flush=True)
if __name__=='__main__':main()
