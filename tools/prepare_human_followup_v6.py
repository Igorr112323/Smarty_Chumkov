"""Manual-CI proposal/snapshot over the ALREADY sealed250; never re-exports it."""
import argparse
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import new_human_v6 as h
from tools.new_human_v6_followup import allocation_proposal, reference_snapshot
from tools.protocol_common import provenance, sha256, write_json
from tools.run_oof_v6 import context, check_plan
from tools.levers_registry_v6 import load as load_front
from tools.registry_v6_next import load as load_prepared
from tools.training_registry import _object, load_registry, load_auxiliary_registry
from tools.data_quality import text_hash


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--registry',default='out/data'); p.add_argument('--front-registry',default='out/front-source')
    p.add_argument('--prepared-registry',default='out/next-source'); p.add_argument('--auxiliary-registry',default='out/auxiliary-source')
    p.add_argument('--out',default='out/v6-human-proposal'); args=p.parse_args(argv)
    context(); check_plan('prepare-only')
    receipt=ROOT/'data/v6_human_proposal_receipt.json'
    if receipt.exists() or receipt.is_symlink(): raise ValueError('completed human allocation/snapshot proposal cannot be repeated')
    parent,val,_=load_registry(args.registry,with_provenance=True)
    front,fprov=load_front(args.front_registry,parent,val)
    _,approval=load_prepared(args.prepared_registry,front)
    aux,aprov=load_auxiliary_registry(Path(args.auxiliary_registry)/'registry',purpose='isolated_silver_experiment')
    directory=Path(args.prepared_registry)
    items,packet=h.load_packet(directory/'human-packets/A')
    other,pb=h.load_packet(directory/'human-packets/B')
    if (items != other or packet['cohort_sha256'] != approval['cohort_sha256']
            or packet['guide_sha256'] != approval['guide_sha256'] or pb['guide_sha256'] != approval['guide_sha256']):
        raise ValueError('immutable original cohort/guide differs')
    ledger=_object(directory/'curator-only-source-lineage.json')['records']
    index={r['pair_id']:r for r in front['train.jsonl']+aux['silver_train.jsonl']}
    # Revalidate factual exposure links, rather than accepting mutable lineage
    # declarations or turning reservation into retrospective independence.
    for r in ledger:
        item=items[r['annotation_id']]; source=index[r['source_pair_id']]
        if (source['split'] != 'train' or source['document_text'] != item['document_text']
                or r['source_document_sha256'] != text_hash(item['document_text'])
                or item['annotation_id'] != 'new-v6-'+item['input_sha256'][:24]):
            raise ValueError('sealed input/source exposure relationship differs')
        if r['origin'] == 'natural_upstream_generated_RAG_answer_after_MT':
            if (source.get('supervision_role') != 'MT_weak_TRAIN_only_never_evaluation_gold'
                    or source['model_output'] != item['model_output']):
                raise ValueError('natural task is not the previously exposed weak TRAIN input')
        elif r['origin'] == 'controlled_new_answer':
            if source.get('source_dataset') != 'gold_v3': raise ValueError('controlled source rights changed')
            unit=source['document_text'][r['source_unit_start']:r['source_unit_end_inclusive']+1]
            m=r['mutation']
            if m:
                pos=m['start_in_source_unit']
                if unit[pos:pos+len(m['before'])] != m['before']: raise ValueError('controlled source unit changed')
                unit=unit[:pos]+m['after']+unit[pos+len(m['before']):]
            if unit != item['model_output']: raise ValueError('new-answer lineage differs from locked input')
        else: raise ValueError('unknown source exposure')
    proposal=allocation_proposal(items,ledger,packet)
    source_lock={'front_manifest_sha256':fprov['manifest_sha256'],'silver_manifest_sha256':aprov['auxiliary_manifest_sha256'],
        'original_preparation_manifest_sha256':approval['manifest_sha256'],'cohort_sha256':packet['cohort_sha256']}
    snapshot=reference_snapshot(items,front['train.jsonl']+aux['silver_train.jsonl'],source_lock)
    out=Path(args.out); out.mkdir(parents=True,exist_ok=False)
    write_json(out/'human-allocation-proposal.json',proposal)
    write_json(out/'reference-snapshot.PRIVATE.json',snapshot)
    report={'schema':'v6-human-followup-preparation-v1','provenance':provenance(),
        'cohort_sha256':packet['cohort_sha256'],'guide_sha256':packet['guide_sha256'], 'allocation':proposal,
        'allocation_proposal_file_sha256':sha256(out/'human-allocation-proposal.json'),
        'reference_snapshot_sha256':sha256(out/'reference-snapshot.PRIVATE.json'),'reference_source_lock':source_lock,
        'reference_coverage':dict(Counter(r['reference_kind'] if r['status']=='exact_input_reference' else r['status'] for r in snapshot['records'])),
        'new_human_labels_received':0,'human_AB_agreement':None,'applied':False,
        'TRAIN_admission_authorized':False,'old_packet_files_changed':False,'fits_or_model_inference_performed':False,
        'held_opened':False,'runtime_promoted':False,'all_pass':True}
    write_json(out/'v6-human-proposal.json',report)
    return 0


if __name__=='__main__':
    try:
        main()
    except Exception as error:
        import os,traceback,re
        if os.environ.get('GITHUB_ACTIONS')=='true':
            message=re.sub(r'https?://[^\s]+','[URL redacted]',str(error))
            write_json(ROOT/'out/v6-human-proposal/v6-oof-failure.json',{
                'schema':'v6-human-pre-fit-input-failure-v1','provenance':provenance(),
                'error_type':type(error).__name__,'error':message[:600],
                'frames':[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(error.__traceback__)],
                'model_fit_or_inference_performed':False,'human_labels_received':0,
                'proposal_applied':False,'all_pass':False})
        raise
