"""Exactly two modern Russian candidate-CE encoders, bounded manual CI only.

No VAL/held, legacy campaign reruns, base-model fits, feature changes, remote
code, random pretrained fallback, publication, or product promotion. Preflight
resolves immutable upstream SHAs before any task input. All task fits are
independently repeated; the actual int8 exports, not estimates, face530MB.
"""
import argparse
from collections import Counter
import copy
from contextlib import contextmanager
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import random
import shutil
import socket
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools import auto_v6_evidence as archive
from tools.protocol_common import provenance,sha256,write_json
from tools.review_gold_v6 import digest

PLAN='data/stage1_modern_encoder_plan.json'
WORKFLOW='.github/workflows/stage1-modern-encoder.yml'
BRANCH='arena/a09b0669-smarty-chumkov'
OUT=ROOT/'out/stage1-modern'
PARAMETERS={'seed':0,'epochs':2,'batch_size':16,'block_learning_rate':2e-5,
            'classifier_learning_rate':1e-3,'weight_decay':.01,'clip_norm':1.,
            'dropout':False,'maximum_encoded_windows':1024,'maximum_per_class':512,
            'candidates_per_pair_per_class':2,'trainable':'last_block_and_new_CLS_only',
            'positive_weight':'fit_weighted_negative_over_positive'}
CANDIDATES=[{'slot':'small','model_id':'deepvk/RuModernBERT-small','revision':'patched-tokenizer'},
            {'slot':'base','model_id':'deepvk/RuModernBERT-base','revision':'patched-tokenizer'}]
WEIGHTS='ce.int8.bin'


def read(path):return archive.strict_json(archive.regular(path).read_bytes())


def plan():
    p=read(ROOT/PLAN)
    if (p.get('schema')!='stage1-modern-encoder-plan-v1' or p.get('candidates')!=CANDIDATES
            or p.get('parameters')!=PARAMETERS or p.get('beta')!=.1 or p.get('minimum_absolute_F1_gain')!=.005
            or p.get('hard_outer_tokenFPR')!=.4 or p.get('weight_budget_bytes')!=530000000
            or p.get('resamples')!=20000 or p.get('seed')!=20261203 or p.get('maximum_candidates')!=2
            or p.get('fresh_fits_per_candidate')!=6 or p.get('independent_refits_per_candidate')!=6
            or any(p.get(k) is not False for k in ('VAL_authorized','held_authorized','full_TRAIN_retrain_authorized',
                'runtime_promotion_authorized','new_base_fits_authorized','feature_changes_authorized','favorable_retry_authorized'))):
        raise ValueError('exact two-candidate protocol, independent fits, inclusion and actual-byte budget required')
    for name,expected in p['files_sha256'].items():
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts or sha256(archive.regular(ROOT/rel))!=expected:
            raise ValueError('modern encoder source pin differs: '+name)
    return p


def context(stage):
    events={'push','workflow_dispatch'} if stage=='fixtures' else {'workflow_dispatch'}
    if (stage not in {'fixtures','preflight','oof','repeat','collect'} or os.environ.get('GITHUB_ACTIONS')!='true'
            or os.environ.get('GITHUB_EVENT_NAME') not in events or os.environ.get('GITHUB_RUN_ATTEMPT')!='1'
            or os.environ.get('GITHUB_REPOSITORY')!=archive.REPO or os.environ.get('GITHUB_REF')!='refs/heads/'+BRANCH
            or os.environ.get('SPANVER_SOURCE_SHA')!=os.environ.get('GITHUB_SHA') or os.environ.get('SPANVER_ACCEPTANCE')):
        raise ValueError('first-attempt source-bound bounded manual encoder CI required')
    expected_stage='oof' if stage in {'repeat','collect'} else stage
    if os.environ.get('SPANVER_MODERN_STAGE')!=expected_stage:
        raise ValueError('registered stage environment differs')
    if stage!='fixtures':
        r=read(ROOT/'data/stage1_report_receipt.json')
        if (not r.get('all_pass') or r.get('conclusion')!='success'
                or r['report_sha256']!=sha256(ROOT/r['report_path'])):
            raise ValueError('authenticated completed part2 reporting prerequisite required')
    terminal='data/stage1_modern_preflight_receipt.json' if stage=='preflight' else 'data/stage1_modern_encoder_receipt.json'
    if stage not in {'fixtures','collect'} and (ROOT/terminal).exists():raise ValueError('closed modern encoder stage cannot be repeated')


def unique_dispatch(stage):
    current=archive.gh('actions/runs/'+os.environ['GITHUB_RUN_ID'])
    history=archive.gh('actions/workflows/stage1-modern-encoder.yml/runs?event=workflow_dispatch&per_page=100')
    own=[r for r in history['workflow_runs'] if r['head_branch']==BRANCH and r['display_title']=='Stage1 modern encoder / '+stage]
    if (history['total_count']>100 or len(own)!=1 or str(own[0]['id'])!=os.environ['GITHUB_RUN_ID']
            or current['path']!=WORKFLOW or current['head_sha']!=os.environ['SPANVER_SOURCE_SHA']):
        raise ValueError('one first-attempt dispatch per bounded encoder stage required')


def fixtures_prerequisite():
    receipt=read(ROOT/'data/stage1_modern_fixtures_receipt.json')
    body=read(ROOT/receipt['report_path'])
    run=archive.gh('actions/runs/'+str(receipt['run_id']))
    if (receipt['report_sha256']!=sha256(ROOT/receipt['report_path']) or body.get('all_pass') is not True
            or body.get('plan_sha256')!=sha256(ROOT/PLAN) or body.get('task_inputs_opened') is not False
            or body.get('pretrained_models_opened') is not False or not body.get('tests')
            or any(body[k] for k in ('failures','errors','skipped')) or run['conclusion']!='success'
            or run['status']!='completed' or run['run_attempt']!=1 or run['head_sha']!=receipt['head_sha']
            or run['path']!=WORKFLOW or run['head_branch']!=BRANCH):
        raise ValueError('same-plan zero-skip authored-only modern-encoder fixtures required')
    return receipt


def protect_payloads():
    from tools.auxiliary_census_v6 import deny_protected_opens
    deny_protected_opens()
    def audit(event,args):
        if event=='open' and args and isinstance(args[0],(str,bytes,os.PathLike)):
            if Path(os.fsdecode(args[0])).name.lower() in {'val.jsonl','val.json','test.jsonl'}:
                raise PermissionError('modern encoder track cannot open VAL/test payloads')
    sys.addaudithook(audit)


def live_download(s,folder):
    from tools.stage1_tradeoff import live_source
    live_source(s)
    subprocess.run(['gh','run','download',str(s['run_id']),'--name',s['artifact_name'],'--dir',str(folder)],check=True)


def deterministic():
    import numpy as np
    import torch
    random.seed(0);np.random.seed(0);torch.manual_seed(0);torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True);torch.backends.quantized.engine='fbgemm'
    return torch


def manifest(folder):
    folder=Path(folder);result={}
    for path in sorted(folder.rglob('*')):
        if path.is_symlink():raise ValueError('regular source/artifact files only')
        if path.is_file() and '.cache' not in path.relative_to(folder).parts:
            result[path.relative_to(folder).as_posix()]={'sha256':sha256(path),'bytes':path.stat().st_size}
    return result


def validate_upstream(model_id,revision,info,card_license):
    import re
    if (model_id not in {x['model_id'] for x in CANDIDATES} or revision!='patched-tokenizer'
            or not re.fullmatch('[0-9a-f]{40}',info['sha']) or info['created_year'] not in (2025,2026)
            or card_license!='apache-2.0'):
        raise ValueError('modern2025/2026 immutable upstream SHA and explicit Apache2 model-card grant required')
    return info['sha']


def download_pretrained(candidate,folder):
    from huggingface_hub import HfApi,snapshot_download
    api=HfApi();info=api.model_info(candidate['model_id'],revision=candidate['revision'],files_metadata=True)
    license_id=getattr(info.card_data,'license',None)
    identity={'model_id':candidate['model_id'],'requested_revision':candidate['revision'],'sha':info.sha,
              'created_utc':info.created_at.isoformat(),'created_year':info.created_at.year,
              'upstream_license':license_id,'trust_remote_code':False}
    resolved=validate_upstream(candidate['model_id'],candidate['revision'],identity,license_id)
    # Resolve the mutable ref BEFORE download; never try main after task quality.
    snapshot_download(repo_id=candidate['model_id'],revision=resolved,local_dir=str(folder),
        allow_patterns=['*.json','*.safetensors','*.txt','*.model','*.md','LICENSE*','NOTICE*'])
    if not list(Path(folder).glob('*.safetensors')):raise ValueError('real safetensors weights required; no random/bin fallback')
    if not (Path(folder)/'README.md').is_file():raise ValueError('pinned model card/license evidence required')
    identity['files']=manifest(folder)
    identity['model_card_sha256']=sha256(Path(folder)/'README.md')
    identity['license_scope']='upstream Apache2 model-card metadata at pinned revision; not a legal opinion or redistribution certification'
    write_json(Path(folder).parent/'upstream.json',identity)
    return identity


def pretrained(folder):
    from transformers import AutoConfig,AutoModel,AutoTokenizer
    torch=deterministic();folder=Path(folder)
    config=AutoConfig.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False)
    if config.model_type!='modernbert' or getattr(config,'auto_map',None):raise ValueError('native ModernBERT only; no remote model code')
    config.reference_compile=False
    model,loading=AutoModel.from_pretrained(str(folder),config=config,local_files_only=True,trust_remote_code=False,
        use_safetensors=True,attn_implementation='eager',torch_dtype=torch.float32,output_loading_info=True)
    # Known masked-LM task heads may be unused by AutoModel. No encoder
    # parameter may be missing/reinitialized; no catch-and-random fallback.
    if loading.get('missing_keys') or loading.get('mismatched_keys') or loading.get('error_msgs'):
        raise ValueError('pretrained encoder has missing/mismatched/reinitialized tensors')
    unexpected=loading.get('unexpected_keys',[])
    if any(not (k.startswith('head.') or k.startswith('decoder.')) for k in unexpected):
        raise ValueError('unexpected non-MLM-head tensor in pretrained checkpoint')
    tokenizer=AutoTokenizer.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False,use_fast=True)
    if any(getattr(tokenizer,k,None) is None for k in ('cls_token_id','sep_token_id','pad_token_id')):
        raise ValueError('joint input special tokens required')
    return model.eval(),tokenizer,{'loading_info':loading,'model_type':config.model_type,
        'parameters':sum(x.numel() for x in model.parameters()),'layers':len(model.layers),
        'hidden_size':config.hidden_size,'attention':'native eager CPU; reference_compile=False'}


def joint(encoder):
    import torch
    class Joint(torch.nn.Module):
        def __init__(self,base):
            super().__init__();self.encoder=base;self.classifier=torch.nn.Linear(base.config.hidden_size,1)
        def forward(self,ids,mask):
            hidden=self.encoder(input_ids=ids,attention_mask=mask,output_attentions=False,
                                output_hidden_states=False,return_dict=True).last_hidden_state
            return self.classifier(hidden[:,0]).squeeze(-1)
    return Joint(encoder)


def state_digest(state):
    import torch
    h=hashlib.sha256()
    def visit(v):
        if isinstance(v,torch.Tensor):
            h.update(str(v.dtype).encode());h.update(str(tuple(v.shape)).encode())
            if v.is_quantized:
                h.update(v.int_repr().contiguous().numpy().tobytes());h.update(repr((v.q_scale(),v.q_zero_point())).encode())
            else:h.update(v.detach().cpu().contiguous().numpy().tobytes())
        elif isinstance(v,dict):
            for k in sorted(v):h.update(str(k).encode());visit(v[k])
        elif isinstance(v,(tuple,list)):
            h.update(type(v).__name__.encode())
            for value in v:visit(value)
        elif v is None or isinstance(v,(str,int,float,bool,torch.dtype)):h.update(repr(v).encode())
        else:raise TypeError('unsupported primitive state digest')
    visit(state)
    return h.hexdigest()


def tensor_digest(values):
    return state_digest({n:t for n,t in values.items()})


def quantize(model,tokenizer,folder,identity,dependency_bytes,budget):
    import torch
    from spanver.quantized_encoder import write_state
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    original=sum(isinstance(m,torch.nn.Linear) for m in model.modules())
    quantized=torch.ao.quantization.quantize_dynamic(model.eval(),{torch.nn.Linear},dtype=torch.qint8).eval()
    count=sum(isinstance(m,torch.ao.nn.quantized.dynamic.Linear) for m in quantized.modules())
    if not original or count!=original:raise ValueError('every Linear, including CLS, must really be dynamic qint8')
    model.encoder.config.save_pretrained(str(folder));tokenizer.save_pretrained(str(folder))
    write_state(torch,quantized.state_dict(),folder/WEIGHTS)
    files=manifest(folder);size=files[WEIGHTS]['bytes'];total=size+dependency_bytes
    record={'schema':'modernbert-candidate-CE-dynamic-int8-v1','upstream':identity,'files':files,
            'new_CE_state_bytes':size,'new_CE_bundle_bytes':sum(q['bytes'] for q in files.values()),
            'existing_frozen_dependency_bundle_bytes':dependency_bytes,'combined_inference_weight_budget_bytes':total,
            'weight_budget_bytes':budget,'weight_budget_met':total<=budget,'quantized_Linear_modules':count,
            'float_embeddings_and_norms_retained':True,'state_logical_sha256':state_digest(quantized.state_dict()),
            'runtime':{'reference_compile':False,'attn_implementation':'eager','trust_remote_code':False},
            'RAM_measured':False,'tokenizer_and_config_not_called_int8':True}
    write_json(folder/'int8-manifest.json',record)
    return quantized,record


def load_quantized(folder):
    from transformers import AutoConfig,AutoModel,AutoTokenizer
    from spanver.quantized_encoder import read_state
    torch=deterministic();folder=Path(folder);record=read(folder/'int8-manifest.json')
    for name,spec in record['files'].items():
        path=archive.regular(folder/name)
        if sha256(path)!=spec['sha256'] or path.stat().st_size!=spec['bytes']:raise ValueError('actual int8 bundle SHA/size differs')
    config=AutoConfig.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False)
    if (config.model_type!='modernbert' or record.get('runtime')!=
            {'reference_compile':False,'attn_implementation':'eager','trust_remote_code':False}):
        raise ValueError('native eager ModernBERT runtime contract required')
    # Upstream4.53.3 ModernBertConfig.to_dict deliberately removes this field.
    # Restore the registered CPU setting explicitly, never accept compiled mode.
    config.reference_compile=False
    # This is a strict reconstruction template, NOT a pretrained fallback.
    # Every tensor is replaced below with the authenticated int8 state.
    module=joint(AutoModel.from_config(config,trust_remote_code=False,attn_implementation='eager'))
    module=torch.ao.quantization.quantize_dynamic(module.eval(),{torch.nn.Linear},dtype=torch.qint8).eval()
    module.load_state_dict(read_state(torch,folder/WEIGHTS),strict=True)
    if state_digest(module.state_dict())!=record['state_logical_sha256']:raise ValueError('strict int8 reconstruction differs')
    tokenizer=AutoTokenizer.from_pretrained(str(folder),local_files_only=True,trust_remote_code=False,use_fast=True)
    return module,tokenizer,record


@contextmanager
def network_denied():
    connect,connection=socket.socket.connect,socket.create_connection
    def refuse(*a,**k):raise AssertionError('offline reload attempted network')
    socket.socket.connect=refuse;socket.create_connection=refuse
    try:yield
    finally:socket.socket.connect=connect;socket.create_connection=connection


def padded(rows,pad):
    import torch
    if not rows:raise ValueError('nonempty batch required')
    width=max(len(r['ids']) for r in rows)
    return (torch.tensor([r['ids']+[pad]*(width-len(r['ids'])) for r in rows],dtype=torch.long),
            torch.tensor([[1]*len(r['ids'])+[0]*(width-len(r['ids'])) for r in rows],dtype=torch.long))


def dependency_inventory(p):
    from tools.assemble_weights import assemble
    from spanver.model_features import weights_files,weights_sha
    folder=OUT/'dependencies';folder.mkdir(parents=True,exist_ok=False)
    live_download(p['sources']['freeze'],folder/'freeze')
    raw=folder/'freeze';receipt=read(ROOT/'data/v6_final_campaign/freeze-receipt.json')
    if sha256(raw/'numerical-files.json')!=receipt['raw_manifest_sha256']:
        raise ValueError('frozen inference file manifest differs')
    # Do not open/hash task rows, prefit matrices or predictions in preflight.
    # Only inference assets selected below are consumed from this raw archive.
    sealed={e['path']:e for e in read(raw/'numerical-files.json')}
    for name in ('frozen-configuration.json','policy.json'):
        if sha256(archive.regular(raw/name))!=sealed[name]['sha256']:
            raise ValueError('frozen inference configuration differs')
    assemble(ROOT/'weights/rubert-tiny2',ROOT/'models/rubert-tiny2')
    baseline=ROOT/'models/rubert-tiny2'
    if weights_sha(baseline)!=p['base_feature_encoder_sha256']:raise ValueError('actual base encoder bundle differs from frozen features')
    config=read(folder/'freeze/frozen-configuration.json')
    paths=[*weights_files(baseline),folder/'freeze/frozen-configuration.json',folder/'freeze/policy.json']
    for spec in config['base_models'].values():
        paths.extend([folder/'freeze'/spec['folder']/'base-models.json',folder/'freeze'/spec['folder']/'idf.json'])
    if 'meta_model' in config:paths.append(folder/'freeze'/config['meta_model']['path'])
    for path in paths:
        archive.regular(path)
        if path.is_relative_to(raw):
            name=path.relative_to(raw).as_posix();entry=sealed[name]
            if path.stat().st_size!=entry['bytes'] or sha256(path)!=entry['sha256']:
                raise ValueError('frozen inference asset differs from sealed manifest')
    inventory=[{'component':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'sha256':sha256(path)} for path in paths]
    return {'base_feature_encoder_sha256':weights_sha(baseline),'files':inventory,
            'conservative_existing_dependency_bytes':sum(x['bytes'] for x in inventory),
            'scope':'actual frozen full-base inference assets plus tiny2 entire weight/config/tokenizer bundle; not RAM or training caches'}


def preflight(p):
    context('preflight');unique_dispatch('preflight');fixtures_prerequisite();protect_payloads()
    OUT.mkdir(parents=True,exist_ok=False);public=OUT/'public';public.mkdir()
    dependencies=dependency_inventory(p);results={}
    for candidate in CANDIDATES:
        slot=candidate['slot'];phase='immutable upstream/license resolution'
        try:
            folder=OUT/'models'/slot;folder.mkdir(parents=True)
            identity=download_pretrained(candidate,folder/'source')
            phase='real pretrained eager CPU load'
            encoder,tokenizer,info=pretrained(folder/'source');torch=deterministic()
            synthetic=tokenizer('В отчёте указано десять объектов.','Указано двадцать объектов.',return_tensors='pt')
            with torch.inference_mode():
                output=encoder(input_ids=synthetic['input_ids'],attention_mask=synthetic['attention_mask'],output_attentions=True)
            if (not output.attentions or len(output.attentions)!=info['layers'] or not bool(torch.isfinite(output.last_hidden_state).all())
                    or not all(bool(torch.isfinite(a).all()) for a in output.attentions)):
                raise ValueError('real hidden/attention tensors unavailable or nonfinite')
            phase='actual int8 export and strict offline reload'
            module=joint(encoder).eval();quantized,record=quantize(module,tokenizer,folder/'int8',identity,
                dependencies['conservative_existing_dependency_bytes'],p['weight_budget_bytes'])
            ids,mask=synthetic['input_ids'],synthetic['attention_mask']
            with torch.inference_mode():expected=quantized(ids,mask)
            del module,encoder,quantized,output;gc.collect()
            with network_denied():
                loaded,_,again=load_quantized(folder/'int8')
                with torch.inference_mode():actual=loaded(ids,mask)
            if not bool(torch.equal(expected,actual)) or not bool(torch.isfinite(actual).all()):raise ValueError('offline int8 reload output mismatch')
            results[slot]={'slot':slot,'model_id':candidate['model_id'],'status':'eligible' if record['weight_budget_met'] else 'infeasible_weight_budget',
                'immutable_upstream':identity,'model':info,'int8':record,'offline_strict_reload_exact':True,
                'task_inputs_opened':False,'task_training_or_quality_performed':False}
            write_json(folder/'candidate-preflight.json',results[slot]);del loaded;gc.collect()
        except Exception as e:
            # Technical infeasibility is NOT a negative F1 measurement. Never
            # replace a candidate or silently retry after observing task data.
            results[slot]={'slot':slot,'model_id':candidate['model_id'],'status':'technical_infeasible',
                'phase':phase,'error_type':type(e).__name__,'error':str(e)[:1200],
                'task_inputs_opened':False,'task_training_or_quality_performed':False,'quality':None}
            (OUT/'raw').mkdir(exist_ok=True)
            (OUT/'raw'/f'{slot}-preflight-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        print('Modern encoder preflight',slot,results[slot]['status'],flush=True)
    report={'schema':'stage1-modern-encoder-preflight-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),
        'candidates':results,'dependencies':dependencies,'maximum_candidates':2,'task_inputs_opened':False,
        'task_fits_performed':False,'task_quality_measured':False,'VAL_or_held_payload_opened':False,
        'runtime_promoted':False,'all_pass':True,'PASS_means':'both fixed candidates have explicit compatibility/budget outcomes, NOT quality acceptance'}
    write_json(public/'preflight.json',report)


def selected_coordinates(pairs):
    from spanver.claims import candidate_spans
    from spanver.evaluate import iou
    selected=[]
    for q in pairs:
        if q.get('split')!='train':raise ValueError('only excluded fit-local TRAIN CE donors allowed')
        grouped={0:[],1:[]}
        for start,end,_ in candidate_spans(q['model_output']):
            label=int(any(iou(start,end,g['start'],g['end'])>=.5 for g in q['spans']))
            grouped[label].append((start,end))
        own=[]
        for label in (0,1):
            items=sorted(grouped[label],key=lambda pos:digest([q['pair_id'],*pos]))[:2]
            own.extend((start,end,label) for start,end in items)
        factor=.35 if q.get('source_dataset')=='approved-train-derived-microclaims' else 1.
        for start,end,label in own:
            selected.append({'pair_id':q['pair_id'],'start':start,'end':end,'label':label,
                             'weight':factor/math.sqrt(max(1,len(own)))})
    return selected


def encode_training(pairs,tokenizer):
    from spanver.pair_verifier import Inputs
    coordinates=selected_coordinates(pairs);by_pair={};grouped={};stats=Counter()
    for r in coordinates:by_pair.setdefault(r['pair_id'],[]).append(r)
    encode=lambda text:tokenizer(text,add_special_tokens=False,truncation=False)['input_ids']
    for q in pairs:
        builder=Inputs(encode,tokenizer.cls_token_id,tokenizer.sep_token_id,q['document_text'])
        for r in by_pair.get(q['pair_id'],[]):
            windows=builder.for_fragment(q['model_output'][r['start']:r['end']+1])
            for ids,_types in windows:
                key=tuple(ids);cell=grouped.setdefault(key,{'labels':set(),'weight':0.,'occurrences':0})
                cell['labels'].add(r['label']);cell['weight']+=r['weight']/len(windows);cell['occurrences']+=1
                stats['encoded_windows_before_dedup']+=1
    labels={0:[],1:[]}
    for ids,cell in grouped.items():
        if len(cell['labels'])!=1:stats['encoded_label_conflicts_quarantined']+=1;continue
        label=next(iter(cell['labels']))
        labels[label].append({'ids':list(ids),'label':label,'weight':cell['weight']/cell['occurrences']})
    encoded=[]
    for label in (0,1):encoded.extend(sorted(labels[label],key=lambda r:digest(r['ids']))[:512])
    encoded.sort(key=lambda r:digest(r['ids']))
    if not encoded or {r['label'] for r in encoded}!={0,1}:raise ValueError('both encoded TRAIN classes required after quarantine')
    stats.update(selected_candidate_rows=len(coordinates),unique_unambiguous_before_cap=sum(map(len,labels.values())),
                 encoded_fit_windows=len(encoded),positive_fit_windows=sum(r['label'] for r in encoded))
    return encoded,coordinates,dict(stats)


def validate_encoded(rows):
    if (not isinstance(rows,list) or not rows or len(rows)>1024
            or {r.get('label') for r in rows}!={0,1}
            or any(sum(r['label']==label for r in rows)>512 for label in (0,1))):
        raise ValueError('registered1024/512class bounded two-class encoded fit rows required')
    for r in rows:
        if (set(r)!={'ids','label','weight'} or type(r['label']) is not int
                or not isinstance(r['ids'],list) or not 3<=len(r['ids'])<=259
                or any(type(t) is not int or t<0 for t in r['ids'])
                or type(r['weight']) not in (int,float) or not math.isfinite(r['weight']) or r['weight']<=0):
            raise ValueError('finite weighted nonempty joint inputs, no extra task fields, required')
    if len({tuple(r['ids']) for r in rows})!=len(rows):
        raise ValueError('encoded inputs must be deduplicated and conflicts quarantined')
    return True


def fit(source,inputs,out,p,dependency_bytes):
    context('repeat');protect_payloads();torch=deterministic()
    from safetensors.torch import save_file
    rows=read(inputs);validate_encoded(rows)
    encoder,tokenizer,_=pretrained(source)
    if max(t for r in rows for t in r['ids'])>=encoder.config.vocab_size:
        raise ValueError('encoded tokens outside authenticated pretrained vocabulary')
    module=joint(encoder)
    for param in module.encoder.parameters():param.requires_grad_(False)
    for param in module.encoder.layers[-1].parameters():param.requires_grad_(True)
    frozen={n:x for n,x in module.named_parameters() if not x.requires_grad}
    before_frozen=tensor_digest(frozen);before_last=tensor_digest(module.encoder.layers[-1].state_dict())
    initial_trainable=tensor_digest({n:x for n,x in module.named_parameters() if x.requires_grad})
    pos=sum(r['weight'] for r in rows if r['label']);neg=sum(r['weight'] for r in rows if not r['label'])
    loss_fn=torch.nn.BCEWithLogitsLoss(pos_weight=torch.tensor([neg/pos]),reduction='none')
    optimizer=torch.optim.AdamW([{'params':module.encoder.layers[-1].parameters(),'lr':2e-5},
                                 {'params':module.classifier.parameters(),'lr':1e-3}],weight_decay=.01)
    generator=torch.Generator().manual_seed(0);curve=[]
    for epoch in range(2):
        module.train();module.encoder.eval();permutation=torch.randperm(len(rows),generator=generator).tolist();total=mass=0.
        for begin in range(0,len(rows),16):
            batch=[rows[i] for i in permutation[begin:begin+16]];ids,mask=padded(batch,tokenizer.pad_token_id)
            y=torch.tensor([r['label'] for r in batch],dtype=torch.float32);w=torch.tensor([r['weight'] for r in batch],dtype=torch.float32)
            optimizer.zero_grad(set_to_none=True);losses=loss_fn(module(ids,mask),y);loss=(losses*w).sum()/w.sum()
            if not bool(torch.isfinite(loss)):raise ValueError('nonfinite CE loss')
            loss.backward();torch.nn.utils.clip_grad_norm_([x for x in module.parameters() if x.requires_grad],1.);optimizer.step()
            total+=float((losses.detach()*w).sum());mass+=float(w.sum())
        curve.append({'epoch':epoch+1,'weighted_TRAIN_loss':total/mass})
        print('Modern CE fresh fit',Path(out).name,'epoch',epoch+1,'loss',total/mass,flush=True)
    learned={n:x.detach().cpu().contiguous() for n,x in module.named_parameters() if x.requires_grad}
    after_last=tensor_digest(module.encoder.layers[-1].state_dict())
    if tensor_digest(frozen)!=before_frozen or after_last==before_last or tensor_digest(learned)==initial_trainable:
        raise ValueError('frozen tensors changed or no genuine last-block task learning')
    out=Path(out);out.mkdir(parents=True,exist_ok=False);save_file(learned,str(out/'learned.safetensors'))
    identity=read(Path(source).parent/'upstream.json')
    quantized,int8=quantize(module,tokenizer,out/'int8',identity,dependency_bytes,p['weight_budget_bytes'])
    if not int8['weight_budget_met']:raise ValueError('actual trained int8 weights exceed530000000bytes')
    with network_denied():
        restored,_,restored_manifest=load_quantized(out/'int8')
        sample=rows[:2];ids,mask=padded(sample,tokenizer.pad_token_id)
        with torch.inference_mode():
            if not torch.equal(quantized(ids,mask),restored(ids,mask)):raise ValueError('trained int8 offline reload differs')
    report={'schema':'stage1-modern-CE-fit-v1','provenance':provenance(),'parameters':PARAMETERS,
        'plan_sha256':sha256(ROOT/PLAN),'inputs_sha256':sha256(inputs),'learned_tensors_sha256':tensor_digest(learned),
        'frozen_tensors_sha256':before_frozen,'frozen_tensors_unchanged':True,'last_block_changed':True,
        'initial_last_block_sha256':before_last,'learned_last_block_sha256':after_last,
        'trainable_parameters':sum(x.numel() for x in learned.values()),'TRAIN_loss':curve,'int8':int8,
        'encoded_fit_windows':len(rows),'weighted_positive_class_factor':neg/pos,
        'offline_strict_reload_exact':True}
    write_json(out/'fit.json',report)


def compare_refits(first,repeat):
    keys=('inputs_sha256','plan_sha256','learned_tensors_sha256','frozen_tensors_sha256','initial_last_block_sha256','learned_last_block_sha256','trainable_parameters','TRAIN_loss')
    if any(first[k]!=repeat[k] for k in keys) or first['int8']['state_logical_sha256']!=repeat['int8']['state_logical_sha256']:
        raise ValueError('independent-process fresh refit differs; no best-of-two selection')
    return True


def score_pairs(rows,tables,model,tokenizer):
    import torch
    from spanver.pair_verifier import Inputs,score_rows,blend
    own={};stats=[]
    def forward(items):
        batch=[{'ids':list(ids)} for ids,_ in items];ids,mask=padded(batch,tokenizer.pad_token_id)
        with torch.inference_mode():return model(ids,mask).sigmoid().tolist()
    for q in rows:
        builder=Inputs(lambda t:tokenizer(t,add_special_tokens=False,truncation=False)['input_ids'],tokenizer.cls_token_id,tokenizer.sep_token_id,q['document_text'])
        table=tables[q['pair_id']];risks,counts=score_rows(table['rows'],q['model_output'],builder,forward)
        own[q['pair_id']]=blend(table,risks,.1);stats.append(counts)
    return own,{'pairs':len(rows),'candidate_rows':sum(v['candidate_rows'] for v in stats),
                'all_candidate_windows_processed':True,'fixed_beta':.1}


def preflight_prerequisite(p):
    receipt=read(ROOT/'data/stage1_modern_preflight_receipt.json');report=read(ROOT/receipt['report_path'])
    if (not receipt.get('all_pass') or receipt['report_sha256']!=sha256(ROOT/receipt['report_path'])
            or report['plan_sha256']!=sha256(ROOT/PLAN) or report['task_inputs_opened'] is not False
            or report['all_pass'] is not True or set(report['candidates'])!={'small','base'}
            or any(r['status'] not in {'eligible','technical_infeasible','infeasible_weight_budget'} for r in report['candidates'].values())):
        raise ValueError('same-plan frozen preflight before any task inputs required')
    run=archive.gh('actions/runs/'+str(receipt['run_id']))
    if run['conclusion']!='success' or run['head_sha']!=receipt['head_sha'] or run['run_attempt']!=1:
        raise ValueError('completed source-bound preflight required')
    return receipt,report


def task_candidate(slot,p):
    context('oof');unique_dispatch('oof');protect_payloads();receipt,preflight_report=preflight_prerequisite(p)
    out=OUT/'task'/slot;public=out/'public';public.mkdir(parents=True,exist_ok=False);raw=out/'raw';raw.mkdir()
    candidate=preflight_report['candidates'][slot]
    base={'schema':'stage1-modern-encoder-candidate-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),
          'slot':slot,'model_id':candidate['model_id'],'preflight_run_id':receipt['run_id'],
          'upstream_commit_sha':candidate.get('immutable_upstream',{}).get('sha'),
          'preflight_status':candidate['status'],
          'pretrained_model':candidate.get('model'),
          'pretrained_license':candidate.get('immutable_upstream',{}).get('upstream_license'),
          'pretrained_model_card_sha256':candidate.get('immutable_upstream',{}).get('model_card_sha256'),
          'preflight_CE_int8_state_bytes':candidate.get('int8',{}).get('new_CE_state_bytes'),
          'VAL_or_held_payload_opened':False,'runtime_promoted':False,'base_fits_performed':False}
    if candidate['status']!='eligible':
        write_json(public/'candidate.json',{**base,'status':'preflight_infeasible','preflight':candidate,
            'task_fits_performed':0,'quality':None,'research_inclusion':False,'terminal':True,'all_pass':True});return
    phase='download authenticated frozen sources';invocations=[];completed_scoring_chains=0
    try:
        models=OUT/'model-source'/slot
        artifact=next(x for x in receipt['all_artifacts'] if x['name']=='stage1-modern-'+slot+'-source')
        live_download({'run_id':receipt['run_id'],'head_sha':receipt['head_sha'],'artifact_id':artifact['id'],
            'artifact_name':artifact['name'],'artifact_digest':artifact['digest']},models)
        if read(models/'candidate-preflight.json')!=candidate:raise ValueError('preflight model identity differs')
        for name,spec in candidate['immutable_upstream']['files'].items():
            path=archive.regular(models/'source'/name)
            if sha256(path)!=spec['sha256'] or path.stat().st_size!=spec['bytes']:raise ValueError('immutable pretrained source bytes differ')
        source_root=ROOT/'out/final-sources';source_root.mkdir(parents=True,exist_ok=False)
        for name,spec in p['sources'].items():
            if name=='freeze':continue
            live_download(spec,source_root/name)
        from tools import final_numeric_v6 as n, oof_v6 as oof
        from tools.detector_augmentation import generate
        from tools.stage1_tradeoff import verify_raw
        from transformers import AutoTokenizer
        from spanver.evaluate import metrics
        original=read(ROOT/'data/v6_final_numerical_plan.json')
        phase='load same approved TRAIN sources and frozen OOF/DAG'
        population,chains,folds,groups,info,admission=n.load_population(original)
        stack=source_root/'stack';verify_raw(stack,ROOT/'data/v6_final_campaign/stack-receipt.json')
        if (read(stack/'gold-folds.json')!={'assignment':folds,'groups':groups}
                or read(stack/'exclusion-DAG.json')!=chains or digest(population.gold)!=p['gold_reference_sha256']):
            raise ValueError('original complete source-group folds, gold and whole-chain exclusion DAG required')
        control=read(stack/'predictions/stack_gbm.json')
        control_metrics=metrics(population.gold,lambda q:control[q['pair_id']])
        expected_control=read(ROOT/'docs/reports/v6-final-evidence/stack.json')['arms']['stack_gbm']['OOF']
        if control_metrics!=expected_control:raise ValueError('frozen honest stack_gbm control anchor differs')
        dependency_bytes=preflight_report['dependencies']['conservative_existing_dependency_bytes']
        tokenizer=AutoTokenizer.from_pretrained(str(models/'source'),local_files_only=True,trust_remote_code=False,use_fast=True)
        scored={};proofs=[]
        for chain in chains:
            phase='bounded genuine independent CE fits: '+chain['name']
            excluded=[q for q in population.gold if q['pair_id'] in chain['excluded_ids']]
            parent,isolation=n.isolate(population.parent,excluded,population.lineage)
            micro,augmentation=generate(parent,limit=1400)
            micro_lineage=n.lineage_join(population.parent,population.gold,micro)
            if n.isolate(micro,excluded,micro_lineage)[0]!=micro:
                raise ValueError('fit-local CE microclaim parent/donor/ancestor leakage')
            fit_pairs=parent+micro
            encoded,coordinates,input_info=encode_training(fit_pairs,tokenizer)
            folder=raw/'fits'/chain['name'];folder.mkdir(parents=True)
            inputs=folder/'inputs.json';write_json(inputs,encoded);write_json(folder/'coordinates.json',coordinates)
            for suffix in ('first','independent-repeat'):
                invocation={'chain':chain['name'],'kind':suffix,'started':True,'completed':False}
                invocations.append(invocation)
                subprocess.run([sys.executable,str(Path(__file__).resolve()),'--fit-source',str(models/'source'),
                    '--inputs',str(inputs),'--fit-out',str(folder/suffix),'--dependency-bytes',str(dependency_bytes)],check=True)
                invocation['completed']=True
                write_json(raw/'fit-invocations.json',invocations)
            first,repeat=read(folder/'first/fit.json'),read(folder/'independent-repeat/fit.json')
            compare_refits(first,repeat)
            # Exact repeat evidence remains, duplicate large tensors do not.
            shutil.rmtree(folder/'independent-repeat/int8');(folder/'independent-repeat/learned.safetensors').unlink()
            phase='int8 held-out fold scoring: '+chain['name']
            model,model_tokenizer,model_manifest=load_quantized(folder/'first/int8')
            target=[q for q in population.gold if q['pair_id'] in chain['predict_ids']]
            saved=n.restore_input_units(target,read(stack/'scores'/chain['name']/'gbm.json'))
            scored[chain['name']],scoring=score_pairs(target,saved,model,model_tokenizer)
            n.write_json(raw/'scores'/(chain['name']+'.json'),scored[chain['name']])
            completed_scoring_chains+=1
            proofs.append({'chain':chain['name'],'fresh_fit':True,'independent_process_refit_exact':True,
                'input_info':input_info,'isolation':isolation,'augmentation':augmentation,
                'learned_tensors_sha256':first['learned_tensors_sha256'],'int8_state_sha256':model_manifest['files'][WEIGHTS]['sha256'],
                'combined_inference_weight_budget_bytes':model_manifest['combined_inference_weight_budget_bytes'],
                'weight_budget_met':model_manifest['weight_budget_met'],'offline_reload_exact':True,'scoring':scoring})
            # Full raw isolation ledger can contain IDs; never publish it in issue aggregates.
            write_json(folder/'chain-proof.json',proofs[-1])
            del model;gc.collect()
        if len(proofs)!=6 or len(invocations)!=12 or not all(i['completed'] for i in invocations):
            raise ValueError('exactly6fresh fits and6independent-process refits required')
        phase='disjoint TRAIN policy selection and outer evaluation'
        predictions={};policy_proofs=[]
        for fold in range(3):
            cal=[q for q in population.gold if folds[q['pair_id']]==(fold+1)%3]
            target=[q for q in population.gold if folds[q['pair_id']]==fold]
            policy,_,search=n.select_policy(cal,scored[f'outer-{fold}-inner'],original)
            point,pred=n.measured(target,scored[f'outer-{fold}'],policy);predictions.update(pred)
            n.write_json(raw/'policies'/f'{fold}.json',policy);n.write_json(raw/'policies'/f'{fold}-search.json',search)
            policy_proofs.append({'outer_fold':fold,'policy_sha256':digest(policy),'whole_chain_calibration_excludes_outer':True})
        own=metrics(population.gold,lambda q:predictions[q['pair_id']])
        n.write_json(raw/'predictions.json',predictions);n.write_json(raw/'control-predictions.json',control)
        from tools.noise_v6 import pair_counts
        import numpy as np
        np.savez_compressed(raw/'pair-counts.npz',candidate=pair_counts(population.gold,predictions),control=pair_counts(population.gold,control))
        write_json(raw/'cohort-order.json',{'pair_ids':[q['pair_id'] for q in population.gold],'groups':groups})
        report={**base,'status':'measured','terminal':True,'quality':own,
            'control':control_metrics,'gold_folds':info,
            'fresh_fit_bundles':len(proofs),'independent_process_refits':len(proofs),'all_refits_exact':all(x['independent_process_refit_exact'] for x in proofs),
            'all_actual_int8_weight_budgets_met':all(x['weight_budget_met'] for x in proofs),
            'maximum_actual_combined_weight_bytes':max(x['combined_inference_weight_budget_bytes'] for x in proofs),
            'all_trained_int8_offline_reloads_exact':True,'fold_policies':policy_proofs,
            'task_training_scope':'last ModernBERT block + new CLS,1024window cap,2epochs; not full-model fine-tuning',
            'same_base_features_candidates_and_fixed_beta':True,'per_pair_counts_in_raw_artifact_only':True,
            'task_fits_performed':len(proofs),'research_inclusion':'pending joint OOF comparison/CI aggregation','all_pass':True}
    except Exception as e:
        (raw/'technical-error.txt').write_text(traceback.format_exc(),encoding='utf-8')
        report={**base,'status':'technical_infeasible','phase':phase,'error_type':type(e).__name__,
            'error':'See technical-error.txt in raw CI artifact; task text and IDs are not public aggregates.',
            'terminal':True,'quality':None,'research_inclusion':False,
            'warning':'Technical infeasibility/incomplete fitting is not a measured negative F1 or proof encoder cannot improve.',
            'all_pass':True}
    write_json(raw/'fit-invocations.json',invocations)
    report['fit_invocations_started']=len(invocations)
    report['fit_invocations_completed']=sum(i['completed'] for i in invocations)
    report['held_out_scoring_chains_completed']=completed_scoring_chains
    raw_files=manifest(raw);write_json(out/'raw-files.json',raw_files)
    report['raw_manifest_sha256']=sha256(out/'raw-files.json')
    write_json(public/'candidate.json',report)
    print('Terminal bounded modern candidate',slot,report['status'],'fit invocations',len(invocations),flush=True)


def collect(p):
    context('collect');protect_payloads()
    import numpy as np
    from tools import bootstrap_v6 as boot
    folders=ROOT/'out/stage1-modern-collected';results={};matrices={};order=None
    for slot in ('small','base'):
        paths=list(folders.rglob(slot+'/public/candidate.json'))
        if not paths:paths=list(folders.rglob('stage1-modern-'+slot+'-results/public/candidate.json'))
        if len(paths)!=1:raise ValueError('one explicit terminal candidate artifact per registered slot required')
        body=read(paths[0]);results[slot]=body
        if (body['slot']!=slot or body['provenance']['sha']!=provenance()['sha']
                or str(body['provenance']['run_id'])!=os.environ['GITHUB_RUN_ID']
                or body['plan_sha256']!=sha256(ROOT/PLAN) or body.get('terminal') is not True
                or body.get('all_pass') is not True or body['status'] not in {'measured','technical_infeasible','preflight_infeasible'}):
            raise ValueError('source-bound terminal candidate result required')
        if body.get('raw_manifest_sha256'):
            raw_manifest=paths[0].parent.parent/'raw-files.json'
            if sha256(raw_manifest)!=body['raw_manifest_sha256']:raise ValueError('candidate raw manifest differs')
            for name,spec in read(raw_manifest).items():
                raw_path=archive.regular(raw_manifest.parent/'raw'/name)
                if sha256(raw_path)!=spec['sha256'] or raw_path.stat().st_size!=spec['bytes']:
                    raise ValueError('candidate raw artifact bytes differ')
        if body['status']=='measured':
            raw=paths[0].parent.parent/'raw';current=read(raw/'cohort-order.json')
            if order is not None and order!=current:raise ValueError('same paired cohort/order/groups required')
            order=current
            arrays=np.load(raw/'pair-counts.npz',allow_pickle=False)
            matrices[slot]={k:arrays[k] for k in ('candidate','control')}
    summary={};groups=order['groups'] if order else []
    if matrices:
        reference=next(iter(matrices.values()))['control']
        if any(not np.array_equal(m['control'],reference) for m in matrices.values()):raise ValueError('matched frozen control differs across candidates')
        w=boot.weights(len(reference),p['resamples'],p['seed']);cw=boot.weights(len(groups),p['resamples'],p['seed']+1)
        for slot,m in matrices.items():
            grouped={k:np.asarray([a[g].sum(axis=0) for g in groups]) for k,a in m.items()}
            summary[slot]={'document_source_components':boot.paired_summary(grouped['candidate'],grouped['control'],cw,family_size=2),
                           'whole_pair_sensitivity':boot.paired_summary(m['candidate'],m['control'],w,family_size=2)}
        for scope in ('document_source_components','whole_pair_sensitivity'):
            for metric in ('SpanF1','tokenFPR'):
                # Infeasible slots get p1, retaining the preregistered family2.
                pv={slot:summary[slot][scope][metric]['centered_bootstrap_p_two_sided'] if slot in summary else 1. for slot in ('small','base')}
                adjusted=boot.holm(pv)
                for slot in summary:summary[slot][scope][metric]['Holm_p_family2']=adjusted[slot]
    included=[]
    for slot,body in results.items():
        if body['status']=='measured':
            stats=summary[slot]['document_source_components'];gain=stats['SpanF1']['delta_vs_control']
            take=(gain>=.005 and body['quality']['token_level']['fpr']<=.4 and body['all_refits_exact']
                  and body['all_actual_int8_weight_budgets_met'] and body['all_trained_int8_offline_reloads_exact'])
            body['research_inclusion']=take;body['uncertainty']=summary[slot]
            if take:included.append(slot)
    selected=max(included,key=lambda slot:(results[slot]['quality']['span_level']['f1'],-results[slot]['quality']['token_level']['fpr'],
        -results[slot]['maximum_actual_combined_weight_bytes'],slot=='small')) if included else None
    public_results={}
    for slot,body in results.items():
        # Fold/source IDs and all per-pair material remain in raw artifacts.
        # The public transport is aggregates/model identities only.
        public_results[slot]={k:v for k,v in body.items() if k not in {'gold_folds','preflight'}}
        if 'preflight' in body:
            public_results[slot]['preflight_status']=body['preflight']['status']
            public_results[slot]['preflight_phase']=body['preflight'].get('phase')
    report={'schema':'stage1-modern-encoder-result-v1','provenance':provenance(),'plan_sha256':sha256(ROOT/PLAN),
        'candidates':public_results,'fixed_candidates':2,'selected_research_candidate':selected,'all_candidates_terminal':True,
        'held_opened':False,'VAL_or_held_payload_opened':False,'runtime_promoted':False,'full_TRAIN_retrain_performed':False,
        'all_pass':True,'PASS_means':'bounded track has terminal measured/infeasible outcomes, not model acceptance',
        'limits':'Conditional component/pair bootstrap; not model/annotation/adaptive-selection uncertainty, not independent held. Technical infeasibility is not negative F1.'}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'public').mkdir(exist_ok=True);write_json(OUT/'public/modern-encoder.json',report)


def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--stage',choices=['guard','preflight','oof','collect']);a.add_argument('--slot',choices=['small','base'])
    a.add_argument('--fit-source');a.add_argument('--inputs');a.add_argument('--fit-out');a.add_argument('--dependency-bytes',type=int)
    args=a.parse_args();p=plan()
    if args.fit_source:
        if not args.inputs or not args.fit_out or args.dependency_bytes is None:raise ValueError('complete independent fit proof required')
        fit(args.fit_source,args.inputs,args.fit_out,p,args.dependency_bytes)
    elif args.stage=='guard':context(os.environ['SPANVER_MODERN_STAGE'])
    elif args.stage=='preflight':preflight(p)
    elif args.stage=='oof' and args.slot:task_candidate(args.slot,p)
    elif args.stage=='collect':collect(p)
    else:raise ValueError('explicit bounded stage required')


if __name__=='__main__':main()
