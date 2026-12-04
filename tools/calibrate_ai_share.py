"""CI-only synthetic source-mixture calibration with source-disjoint validation.

This is not credible annotation of real AI fraction. Response texts may be
copied/human/AI; labels are MECHANICAL SOURCE fractions only. All underlying
texts come from approved train/val; no protected, semantic or legacy data.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import model_features, share_calibration
from spanver.module import verify
from tools.make_calibration import sentences, build_document, pick, interleave, SHARES, SHARE_DEFINITION
from tools.training_registry import load_registry
from tools.protocol_common import provenance, write_json, sha256, source_manifest

GROUPS={'train':12,'val':6}
COUNT=40


def mixtures(pairs, role):
    groups=[[] for _ in range(GROUPS[role])]
    for i,p in enumerate(sorted(pairs,key=lambda p:hashlib.sha256(p['pair_id'].encode()).hexdigest())):
        groups[i%len(groups)].append(p)
    result=[]
    for group,pool in enumerate(groups):
        document=build_document(pool)
        doc_pool=sentences(document)
        response_pool=[s for p in pool for s in sentences(p['model_output'])]
        count = 4 * (min(COUNT, len(doc_pool), len(response_pool)) // 4)
        if count < 4:
            raise ValueError(f'insufficient complete source sentences in {role}-{group}: document={len(doc_pool)}, response={len(response_pool)}')
        print('mixture source pool', role, group, len(doc_pool), len(response_pool), 'sample_count', count, flush=True)
        for share in SHARES:
            rng=random.Random(1009*group+int(share*100))
            n_response=round(count*share)
            sampled=interleave(pick(doc_pool,count-n_response,rng),pick(response_pool,n_response,rng))
            result.append({'group':f'{role}-{group}','share':n_response/count,'text':' '.join(t for _,t in sampled),
                           'document':document,'n_response':n_response,'n_document':count-n_response,
                           'source_pair_ids':[p['pair_id']for p in pool],
                           'components':[{'source':s,'text':t}for s,t in sampled],
                           'share_definition':SHARE_DEFINITION,'ai_origin_ground_truth':False})
    return result


def errors(rows, curve, field):
    return [{'group':r['group'],'target':r['share'],'raw':r[field],
             'predicted':(pred:=share_calibration.predict(r[field],payload=curve)),
             'absolute_error':abs(pred-r['share'])}for r in rows]


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registry',default='out/data');parser.add_argument('--weights',default='models/rubert-tiny2');parser.add_argument('--out',default='out/share')
    args=parser.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true':parser.error('calibration fit is CI-only')
    train,val,data=load_registry(args.registry,with_provenance=True)
    bundle=model_features.load_model(args.weights);bundle['torch'].set_num_threads(1)
    groups={'train':mixtures(train,'train'),'val':mixtures(val,'val')}
    for split,rows in groups.items():
        for i,row in enumerate(rows):
            raw=verify(row['text'],row['document'])['meta']['ai_share_raw']
            tokens=model_features.answer_token_features(bundle,row['text'],row['document'])
            row.update(lexical=raw,model=share_calibration.model_signal(raw,tokens),answer_tokens=len(tokens))
            print('source mixtures',split,i+1,'/',len(rows),flush=True)
    curves={};evaluations={}
    for backend in ('lexical','model'):
        observations=[(r[backend],r['share'])for r in groups['train']]
        curve=share_calibration.fit(observations);curves[backend]=curve
        validation=errors(groups['val'],curve,backend)
        loo=[];group_loo=[]
        for i,row in enumerate(groups['train']):
            without=share_calibration.fit(observations[:i]+observations[i+1:])
            loo.extend(errors([row],without,backend))
            other=[(r[backend],r['share'])for r in groups['train']if r['group']!=row['group']]
            group_loo.extend(errors([row],share_calibration.fit(other),backend))
        maximum=max(r['absolute_error']for r in validation)
        loo_max=max(r['absolute_error']for r in loo)
        group_max=max(r['absolute_error']for r in group_loo)
        evaluations[backend]={'val_max_error':maximum,'loo_max_error':loo_max,'source_group_loo_max_error':group_max,
                              'validation':validation,'leave_one_mixture_out':loo,'leave_one_source_group_out':group_loo,
                              'all_pass':maximum<=.15 and loo_max<=.15 and group_max<=.15}
    out=Path(args.out)
    out.mkdir(parents=True,exist_ok=True)
    with (out/'source-mixtures.jsonl').open('w',encoding='utf-8') as handle:
        for split,rows in groups.items():
            for row in rows:handle.write(json.dumps(dict(row,split=split),ensure_ascii=False)+'\n')
    payload={'schema':'source-mixture-share-v1','scope':'synthetic document/response sentence-source mixture fraction; NOT verified AI authorship',
             'fit_split':'train','evaluation_split':'val','ai_origin_ground_truth':False,'curves':curves,
             'validation_accepted':all(x['all_pass']for x in evaluations.values()),
             'training_data_sha256':data['training_data_sha256'],'weights_sha256':bundle['sha'],
             'feature_schema_version':model_features.FEATURE_SCHEMA_VERSION,'source_mixtures_sha256':sha256(out/'source-mixtures.jsonl'),
             'training_source':provenance()}
    write_json(out/'share_calibration.json',payload)
    result={'provenance':provenance(),'scope':payload['scope'],**data,'ai_origin_ground_truth':False,
            'source_sha256':source_manifest(),'parameters':{'groups':GROUPS,'sentences_per_mixture':COUNT,'shares':SHARES,
            'model_signal':'0.8*lexical document-overlap deficit + 0.2*mean((1-cosine)/2); NOT head risk'},
            'curves':curves,'backends':evaluations,'config_sha256':sha256(out/'share_calibration.json'),
            'candidate_config':payload,'independent_source_validation':True,
            'all_pass':all(x['all_pass']for x in evaluations.values())}
    write_json(out/'share-calibration.json',result)
    print(json.dumps({k:{n:v for n,v in d.items()if n.endswith('error')or n=='all_pass'}for k,d in evaluations.items()},indent=2))
    return int(not result['all_pass'])


if __name__=='__main__':raise SystemExit(main())
