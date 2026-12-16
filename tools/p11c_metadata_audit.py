"""CI-only mFAVA preexisting mapping vs outer T, aggregate only, no held opens."""
import hashlib, json, os, sys
from pathlib import Path
import v7_ac_collect as v
from data_quality import normalized, text_hash
PHASE='identity'

def main():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 data=Path('docs/reports/v6-auxiliary-evidence/auxiliary-mapping.json').read_bytes();assert hashlib.sha256(data).hexdigest()=='01c102b1e01af8358da8558d62c314cff86713122e9a087c7fba0ca29887182b'
 mapping=json.loads(data)['mfava'];assert len(mapping)==267
 gold_binding=v.reader.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
 selectors={'extra':'train_extra48_pair_member','v2':'gold1200_v2_train_pair_member','v3':'gold1200_v3_train_pair_member'}
 result=[]; seen=[]
 for fold,b in enumerate(v.prior.committed_bindings()[:5]):
  PHASE='fold_'+str(fold); chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));t=chain['outer_target_ids'];seen+=t
  raw=v.p4_member(gold_binding,'registry/gold-qc.json');assert v.reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9'
  payload=v.reader.strict_json(raw);ids=set(t);gold={r['pair_id']:r for r in payload['items'] if r['pair_id'] in ids};del raw,payload
  assert set(gold)==ids
  hashes={text_hash(normalized(r['document_text'])) for r in gold.values()};foldout={}
  for name,field in selectors.items():
   rows=[r for r in mapping if r[field]]
   id_count=sum(r['pair_id'] in ids for r in rows);doc_count=sum(r['document_fingerprint'] in hashes for r in rows)
   either=sum(r['pair_id'] in ids or r['document_fingerprint'] in hashes for r in rows)
   foldout[name]={'mapped_rows':len(rows),'id_overlap':id_count,'normalized_full_document_overlap':doc_count,'union_overlap':either,'not_matched_by_these_checks':len(rows)-either}
  result.append({'fold':fold,'T_pairs':len(t),'sources':foldout});del gold
 assert len(seen)==551 and len(set(seen))==551
 out={'scope':'TRAIN outer T metadata exact-overlap audit; no held files opened','head_sha':os.environ['GITHUB_SHA'],'run_id':int(os.environ['GITHUB_RUN_ID']),'mapping_sha256':hashlib.sha256(data).hexdigest(),'folds':result,'limitations':'IDs and normalized full-document equality only, no semantic/fragment/component/VAL/held check; rights and admission remain unresolved'}
 Path('out/p11c-audit.json').parent.mkdir(parents=True,exist_ok=True);Path('out/p11c-audit.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));PHASE='complete'

if __name__=='__main__':
 try:main()
 except Exception:
  print('P11C_FAILED_PHASE='+PHASE,flush=True);sys.exit(1)
