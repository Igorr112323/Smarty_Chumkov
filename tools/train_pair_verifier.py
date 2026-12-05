"""CI-only joint candidate verification: last BERT block + new CLS classifier.

No blind/control fixture import, early stopping, local fitting or held access.
Training inputs are solely approved TRAIN and declared TRAIN-derived rows.
"""
import argparse
import base64
from collections import Counter
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
import zlib
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ensemble, fast_features, model_runtime, pair_verifier, ranker
from spanver.evaluate import iou, metrics
from tools import campaign_augmentation
from tools.campaign_fnfp import matrices, table_for
from tools.compare_compiled_runtime import tensor_digest
from tools.detector_augmentation import generate as old_generate
from tools.model_feature_cache import load as load_cache
from tools.operating_point import budget_key, search
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.select_multispan import diagnostics
from tools.train_model_head import canonical
from tools.training_registry import load_registry

PARAMETERS={'seed':0,'epochs':2,'batch_size':16,'block_learning_rate':2e-5,
            'classifier_learning_rate':1e-3,'weight_decay':.01,'clip_norm':1.,
            'trainable_block':2,'dropout':False,'positive_weight':'TRAIN negative/positive total weight'}
ALPHAS=(.05,.1,.25)
BETAS=(0.,.05,.1,.25,.5)


def select_candidates(pairs,tables):
    result=[]
    for p in pairs:
        if p.get('split')!='train':raise ValueError('paired fit donors must be approved-role TRAIN')
        grouped={0:[],1:[]}
        for r in tables[p['pair_id']]['rows']:
            quality=max((iou(r['start'],r['end'],s['start'],s['end'])for s in p['spans']),default=0.)
            grouped[int(quality>=.5)].append(r)
        def order(r):return hashlib.sha256(f"{p['pair_id']}|{r['start']}|{r['end']}".encode()).hexdigest()
        selected=[(r,label)for label in (0,1)for r in sorted(grouped[label],key=order)[:2]]
        synthetic=p.get('source_dataset')in ('approved-train-derived-microclaims',campaign_augmentation.SOURCE)
        weight=(.35 if synthetic else 1.)/math.sqrt(max(1,len(selected)))
        for r,label in selected:
            result.append({'pair_id':p['pair_id'],'start':r['start'],'end':r['end'],
                           'label':label,'weight':weight,'synthetic':synthetic})
    return result


def encode_training(pairs,tables,tokenizer):
    selected=select_candidates(pairs,tables);grouped={};coordinates=[];by_pair={}
    for row in selected:by_pair.setdefault(row['pair_id'],[]).append(row)
    encode=lambda text:tokenizer(text,add_special_tokens=False,truncation=False)['input_ids']
    counts=Counter()
    for p in pairs:
        builder=pair_verifier.Inputs(encode,tokenizer.cls_token_id,tokenizer.sep_token_id,p['document_text'])
        for row in by_pair.get(p['pair_id'],[]):
            coordinates.append(row)
            windows=builder.for_fragment(p['model_output'][row['start']:row['end']+1])
            for key in windows:
                cell=grouped.setdefault(key,{'labels':set(),'weight':0.,'occurrences':0})
                cell['labels'].add(row['label']);cell['weight']+=row['weight']/len(windows);cell['occurrences']+=1
                counts['encoded_windows_before_dedup']+=1
        if len(coordinates)%1000<4:print('paired input encoding',len(coordinates),'/',len(selected),flush=True)
    encoded=[]
    for (ids,types),cell in sorted(grouped.items(),key=lambda kv:hashlib.sha256(canonical(kv[0])).hexdigest()):
        if len(cell['labels'])!=1:counts['conflicting_encoded_inputs_quarantined']+=1;continue
        encoded.append({'ids':list(ids),'types':list(types),'label':next(iter(cell['labels'])),
                        'weight':cell['weight']/cell['occurrences']})
    counts.update(selected_candidate_rows=len(selected),unique_unambiguous_joint_inputs=len(encoded),
                  positive_joint_inputs=sum(r['label']for r in encoded))
    return encoded,coordinates,dict(counts)


def make_model(weights):
    import numpy as np
    import torch
    random.seed(0);np.random.seed(0);torch.manual_seed(0);torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    bundle=model_runtime.load_bundle(weights)
    torch.set_num_threads(1)
    if bundle['kind']!='hf':raise ValueError('training requires the pinned original HF tiny2, not an experimental export')
    class Joint(torch.nn.Module):
        def __init__(self,encoder):
            super().__init__();self.encoder=encoder;self.classifier=torch.nn.Linear(encoder.config.hidden_size,1)
        def logits(self,ids,mask,types):
            hidden=self.encoder(input_ids=ids,attention_mask=mask,token_type_ids=types,
                                output_attentions=False,output_hidden_states=False,return_dict=False)[0]
            return self.classifier(hidden[:,0]).squeeze(-1)
        def forward(self,ids,mask,types):return self.logits(ids,mask,types).sigmoid()
    module=Joint(bundle['model'])
    for p in module.encoder.parameters():p.requires_grad_(False)
    for p in module.encoder.encoder.layer[PARAMETERS['trainable_block']].parameters():p.requires_grad_(True)
    return module,bundle


def tensors(rows,torch,pad):
    width=max(len(r['ids'])for r in rows)
    ids=torch.tensor([r['ids']+[pad]*(width-len(r['ids']))for r in rows],dtype=torch.long)
    mask=torch.tensor([[1]*len(r['ids'])+[0]*(width-len(r['ids']))for r in rows],dtype=torch.long)
    types=torch.tensor([r['types']+[0]*(width-len(r['types']))for r in rows],dtype=torch.long)
    return ids,mask,types


def train(weights,input_path,out):
    import torch
    from safetensors.torch import save_file
    rows=[json.loads(line)for line in Path(input_path).read_text().splitlines()]
    if not rows or {r['label']for r in rows}!={0,1}:raise ValueError('paired fit requires both TRAIN classes')
    module,bundle=make_model(weights);out=Path(out);out.mkdir(parents=True,exist_ok=True)
    frozen={name:p for name,p in module.named_parameters()if not p.requires_grad}
    initial_frozen=tensor_digest(frozen)
    initial_trainable=tensor_digest({name:p for name,p in module.named_parameters()if p.requires_grad})
    initial_last=tensor_digest(module.encoder.encoder.layer[2].state_dict())
    pos=sum(r['weight']for r in rows if r['label']);neg=sum(r['weight']for r in rows if not r['label'])
    loss_function=torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([neg/pos]),reduction='none')
    optimizer=torch.optim.AdamW([
        {'params':module.encoder.encoder.layer[2].parameters(),'lr':PARAMETERS['block_learning_rate']},
        {'params':module.classifier.parameters(),'lr':PARAMETERS['classifier_learning_rate']}],weight_decay=PARAMETERS['weight_decay'])
    generator=torch.Generator().manual_seed(0);curve=[]
    for epoch in range(PARAMETERS['epochs']):
        module.train();module.encoder.eval()  # fixed zero-dropout intervention
        permutation=torch.randperm(len(rows),generator=generator).tolist();total=weight=0.;started=time.perf_counter()
        for begin in range(0,len(rows),PARAMETERS['batch_size']):
            batch=[rows[i]for i in permutation[begin:begin+PARAMETERS['batch_size']]]
            ids,mask,types=tensors(batch,torch,bundle['tokenizer'].pad_token_id)
            y=torch.tensor([r['label']for r in batch],dtype=torch.float32)
            w=torch.tensor([r['weight']for r in batch],dtype=torch.float32)
            optimizer.zero_grad(set_to_none=True)
            losses=loss_function(module.logits(ids,mask,types),y)
            loss=(losses*w).sum()/w.sum()
            if not bool(torch.isfinite(loss)):raise ValueError('nonfinite paired training loss')
            loss.backward()
            torch.nn.utils.clip_grad_norm_([p for p in module.parameters()if p.requires_grad],1.)
            optimizer.step();total+=float((losses.detach()*w).sum());weight+=float(w.sum())
            if begin%1600==0:print('paired fresh fit epoch',epoch+1,begin,'/',len(rows),'loss',float(loss.detach()),flush=True)
        curve.append({'epoch':epoch+1,'weighted_train_loss':total/weight,'fit_seconds_not_gate':time.perf_counter()-started})
    module.eval()
    if tensor_digest(frozen)!=initial_frozen:raise ValueError('frozen embeddings/first2blocks changed')
    learned={name:p.detach().cpu().contiguous()for name,p in module.named_parameters()if p.requires_grad}
    learned_digest=tensor_digest(learned)
    final_last=tensor_digest(module.encoder.encoder.layer[2].state_dict())
    if initial_last==final_last:raise ValueError('last BERT block did not learn')
    if learned_digest==initial_trainable:raise ValueError('no task learning occurred')
    save_file(learned,str(out/'learned.safetensors'))
    state={'provenance':provenance(),'parameters':PARAMETERS,'train_inputs_sha256':sha256(input_path),
           'learned_tensors_sha256':learned_digest,'initial_trainable_sha256':initial_trainable,
           'frozen_tensors_sha256':initial_frozen,'frozen_tensors_unchanged':True,
           'initial_last_block_sha256':initial_last,'trained_last_block_sha256':final_last,'last_block_changed':True,
           'trainable_parameters':sum(p.numel()for p in learned.values()),'positive_weight':neg/pos,
           'loss_curve':curve,'source_encoder_sha256':bundle['sha']}
    write_json(out/'paired-fit.json',state)
    return module,bundle,state


def export(module,bundle,folder):
    import torch
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
    sample=torch.full((1,16),bundle['tokenizer'].cls_token_id,dtype=torch.long)
    with torch.no_grad():
        traced=torch.jit.trace(module.eval(),(sample,torch.ones_like(sample),torch.zeros_like(sample)),
            check_inputs=[(sample.repeat(2,2),torch.ones((2,32),dtype=torch.long),torch.zeros((2,32),dtype=torch.long))],strict=True)
        frozen=torch.jit.freeze(traced.eval());torch.jit.save(frozen,str(folder/'model.pt'))
    shutil.copyfile(Path(bundle['directory'])/'tokenizer.json',folder/'tokenizer.json')
    config={'schema':pair_verifier.SCHEMA,'source_encoder_sha256':bundle['sha'],
            'document_tokens':pair_verifier.DOC_TOKENS,'claim_tokens':pair_verifier.CLAIM_TOKENS,
            'document_top':1,'window_pool':'max-all-windows','torch_version':torch.__version__,
            'cls_token_id':bundle['tokenizer'].cls_token_id,'sep_token_id':bundle['tokenizer'].sep_token_id,
            'pad_token_id':bundle['tokenizer'].pad_token_id,'training_source':provenance()}
    write_json(folder/'config.json',config)
    return {name:sha256(folder/name)for name in sorted(pair_verifier.FILES)}


def run(a):
    import numpy as np
    import torch,sklearn
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={'provenance':provenance(),'scope':'joint last-block-finetuned CLS verifier; approved TRAIN only; no blind/held',
            'phase':'verify TRAIN and build joint inputs','all_pass':False,'runtime_promoted':False}
    write_json(out/'paired-training.json',report)
    train_pairs,val,data=load_registry(a.registry,with_provenance=True)
    head=ensemble.load_head(weights=a.weights);cached,cache_source=load_cache(a.feature_cache,data,head['weights_sha256'])
    old_extra,old_manifest=old_generate(train_pairs,limit=400);extra,manifest=campaign_augmentation.generate(train_pairs)
    if cache_source['augmentation']!=old_manifest:raise ValueError('old TRAIN synthetic cache differs')
    all_train=train_pairs+old_extra+extra
    tables={p['pair_id']:cached['train'][p['pair_id']]for p in train_pairs+old_extra}
    for p in extra:tables[p['pair_id']]=ranker.score_candidates(p['model_output'],p['document_text'])
    encoding_bundle=model_runtime.load_bundle(a.weights)
    encoded,coordinates,input_counts=encode_training(all_train,tables,encoding_bundle['tokenizer'])
    original_count=sum(not r['synthetic']for r in coordinates)
    if original_count!=8393:raise ValueError('original8393 candidate sampling changed: '+str(original_count))
    inputs=out/'train-inputs.jsonl';inputs.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n'for r in encoded))
    write_json(out/'training-coordinates.json',coordinates)
    report.update(**data,parameters=PARAMETERS,original_candidates=original_count,augmentation=manifest,
                  old_augmentation=old_manifest,input_counts=input_counts,train_inputs_sha256=sha256(inputs),
                  coordinates_sha256=sha256(out/'training-coordinates.json'),base_head_sha256=sha256(ensemble.DEFAULT_HEAD),
                  feature_cache_source=cache_source['provenance'],phase='two independent fresh paired fits')
    write_json(out/'paired-training.json',report)
    module,bundle,fit_report=train(a.weights,inputs,out/'first')
    subprocess.run([sys.executable,__file__,'--repeat-inputs',str(inputs),'--expected-input-sha',sha256(inputs),
                    '--weights',a.weights,'--out',str(out/'repeat')],check=True)
    repeat=json.loads((out/'repeat/paired-fit.json').read_text())
    if repeat['learned_tensors_sha256']!=fit_report['learned_tensors_sha256']:
        raise ValueError('independent paired fit tensors differ')
    # Loading records directory for the explicit trusted compiled export.
    bundle['directory']=a.weights
    pins=export(module,bundle,out/'paired-verifier')
    specification={'schema':pair_verifier.SCHEMA,'directory':'paired-verifier','beta':.1,'files_sha256':pins}
    verifier=pair_verifier.Verifier(out/'model_head.json',specification,bundle['sha'])
    dev=development();raw={p['pair_id']:cached['val'][p['pair_id']]for p in val}
    runtime_bundle=model_runtime.load_bundle(a.weights);runtime_bundle['torch'].set_num_threads(1)
    for p in dev:raw[p['pair_id']]=fast_features.feature_table(runtime_bundle,p['model_output'],p['document_text'])[0]
    baseline=table_for(val+dev,raw,head,head['policy']['alpha'])
    paired_risks={};stats=[];label_y=[];label_score=[]
    with (out/'paired-evaluation.jsonl').open('w')as f:
        for p in val+dev:
            risks,stat=verifier.scores(baseline[p['pair_id']],p['model_output'],p['document_text'])
            paired_risks[p['pair_id']]={(r['start'],r['end']):v for r,v in zip(baseline[p['pair_id']]['rows'],risks)}
            stats.append(stat)
            f.write(json.dumps({'pair_id':p['pair_id'],'scores':[[s,e,v]for (s,e),v in paired_risks[p['pair_id']].items()]})+'\n')
            if p in val:
                for row,probability in zip(baseline[p['pair_id']]['rows'],risks):
                    label_y.append(int(any(iou(row['start'],row['end'],g['start'],g['end'])>=.5 for g in p['spans'])))
                    label_score.append(probability)
    # Export-vs-eager check on real approved val/dev inputs, no test-data fit.
    parity=0.
    for p in val[:12]:
        builder=pair_verifier.Inputs(lambda text:bundle['tokenizer'](text,add_special_tokens=False)['input_ids'],
            bundle['tokenizer'].cls_token_id,bundle['tokenizer'].sep_token_id,p['document_text'])
        rows=baseline[p['pair_id']]['rows'][:3]
        for row in rows:
            items=builder.for_fragment(p['model_output'][row['start']:row['end']+1])
            encoded_rows=[{'ids':list(ids),'types':list(types)}for ids,types in items]
            ids,mask,types=tensors(encoded_rows,torch,bundle['tokenizer'].pad_token_id)
            with torch.inference_mode():expected=module(ids,mask,types).tolist()
            observed=verifier.forward_batch(items)
            parity=max(parity,max((abs(x-y)for x,y in zip(expected,observed)),default=0.))
    if parity>1e-5:raise ValueError('paired eager/compiled output parity failed')
    from sklearn.metrics import roc_auc_score,log_loss,confusion_matrix
    report.update(phase='free val blend/cut selection',fit=fit_report,repeat=repeat,
                  independent_repeat_exact_match=True,export_max_abs=parity,
                  paired_label_metrics={'scope':'surviving approved val candidate labels, not NLI gold/held',
                    'n':len(label_y),'positive':sum(label_y),'roc_auc':float(roc_auc_score(label_y,label_score)),
                    'log_loss':float(log_loss(label_y,label_score)),
                    'confusion_at_05_tn_fp_fn_tp':confusion_matrix(label_y,[v>=.5 for v in label_score],labels=[0,1]).tolist()},
                  evaluation_scores_sha256=sha256(out/'paired-evaluation.jsonl'),
                  compiled_files_sha256=pins,inference_counts={k:sum(r[k]for r in stats)for k in stats[0]},cells=[])
    write_json(out/'paired-training.json',report)
    best=positive=None
    for alpha in ALPHAS:
        unpaired=table_for(val+dev,raw,head,alpha)
        for beta in BETAS:
            scored={pid:pair_verifier.blend(t,[paired_risks[pid][(r['start'],r['end'])]for r in t['rows']],beta)for pid,t in unpaired.items()}
            base=copy.deepcopy(head['policy']);base['alpha']=alpha
            policy,result,selection=search(val,dev,scored,base,cap=24,global_cap=64)
            curve=selection.pop('observed_curve');path=out/f'curve-{alpha}-{beta}.jsonl'
            path.write_text(''.join(json.dumps(r,separators=(',',':'))+'\n'for r in curve))
            measured=metrics(val,lambda p:ensemble.decode(scored[p['pair_id']],policy))
            if matrices(measured)!=result['val']:raise ValueError('paired selected full raw differs')
            detail=diagnostics(val,raw,scored,policy)
            cell={'alpha':alpha,'beta':beta,'policy':policy,'val':measured,'dev':result['dev'],
                  'threshold_curve_sha256':sha256(path),'threshold_curve_file':path.name,
                  'pareto_curve':selection['pareto_curve'],'threshold_stability':selection['threshold_stability'],
                  'cells_evaluated':selection['unique_cells'],
                  'type_tables':{k:detail[k]for k in ('by_gold_type','stages','fp_by_candidate_type')}}
            report['cells'].append(cell)
            if best is None or budget_key(result)>budget_key(best[0]):best=result,cell
            if beta>0 and (positive is None or budget_key(result)>budget_key(positive[0])):positive=result,cell
            report.update(selected=best[1],best_positive=positive[1]if positive else None)
            write_json(out/'paired-training.json',report)
            print('PAIRED VAL',alpha,beta,measured['span_level'],'FPR',measured['token_level']['fpr'],flush=True)
    chosen=positive[1];candidate=copy.deepcopy(head);candidate['policy']=chosen['policy']
    candidate.pop('span_calibration',None);candidate['pair_verifier']=dict(specification,beta=chosen['beta'])
    candidate['paired_selection_source']=provenance();write_json(out/'model_head.json',candidate)
    predictor=ensemble.Predictor(a.weights,out/'model_head.json')
    actual=metrics(val,lambda p:predictor(p['model_output'],p['document_text'])['spans'])
    if actual!=chosen['val']:raise ValueError('actual paired runtime differs from cached score selection')
    report.update(phase='completed paired fits and runtime check',all_pass=True,
                  actual_runtime_matches_selection=True,head_sha256=sha256(out/'model_head.json'),
                  positive_gain_vs_retained=chosen['val']['span_level']['f1']-.4369747899159664,
                  quality_gain_ge_0015=chosen['val']['span_level']['f1']>=.4369747899159664+.015,
                  all_pass_scope='training/repeat/export/search/runtime completed, NOT semantic/speed/deployment acceptance',
                  blind_read=False,held_read=False,environment={'torch':torch.__version__,'numpy':np.__version__,'sklearn':sklearn.__version__})
    write_json(out/'paired-training.json',report)
    write_json(out/'model-head-candidate.json',{'provenance':provenance(),'sha256':sha256(out/'model_head.json'),
        'encoding':'zlib-base64','data':base64.b64encode(zlib.compress((out/'model_head.json').read_bytes(),9)).decode()})
    return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--registry',default='out/data');p.add_argument('--weights',default='models/rubert-tiny2')
    p.add_argument('--feature-cache');p.add_argument('--out',default='out/paired');p.add_argument('--repeat-inputs');p.add_argument('--expected-input-sha');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('GITHUB_EVENT_NAME')!='workflow_dispatch' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('paired fitting is CI workflow_dispatch only, before any local/blind/protected IO')
    if a.repeat_inputs:
        if sha256(a.repeat_inputs)!=a.expected_input_sha:p.error('independent-repeat input SHA differs')
        train(a.weights,a.repeat_inputs,a.out);return 0
    if not a.feature_cache:p.error('exact CI feature cache is required')
    try:return run(a)
    except Exception as error:
        path=Path(a.out)/'paired-training.json';r=json.loads(path.read_text())if path.exists()else{'provenance':provenance()}
        import traceback
        r.update(all_pass=False,error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc()[-7000:])
        write_json(path,r);raise


if __name__=='__main__':raise SystemExit(main())
