"""CI-only same-weight TorchScript loading/runtime experiment, no task fit.

Export before registry access. Reference and optimized instances are separate;
all approved val + declared dev + synthetic features must be byte-identical.
Benchmarks run in fresh subprocess workers using the unchanged protocol tool.
No blind semantic fixture is opened and no quality threshold is selected here.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import compiled_encoder, ensemble, fast_features, model_features, model_runtime
from spanver.evaluate import metrics
from tools.protocol_common import provenance, sha256, write_json
from tools.select_multierror import development
from tools.training_registry import load_registry


def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def tensor_digest(state):
    digest=hashlib.sha256()
    for name,tensor in sorted(state.items()):
        digest.update(name.encode()+b'\0'+str(tensor.dtype).encode()+b'\0'+str(tuple(tensor.shape)).encode()+b'\0')
        digest.update(tensor.detach().contiguous().cpu().numpy().tobytes())
    return digest.hexdigest()


def export(weights,out,strategies=('traced','frozen')):
    import torch
    reference=model_runtime.load_bundle(weights)
    if reference['kind']!='hf' or reference['model'].config.model_type!='bert':
        raise ValueError('this explicit experiment supports the existing frozen BERT only')
    torch.set_num_threads(1)
    model=reference['model']
    source_tensors=tensor_digest(model.state_dict())
    class Forward(torch.nn.Module):
        def __init__(self,encoder):
            super().__init__();self.encoder=encoder
        def forward(self,ids):
            value=self.encoder(input_ids=ids,attention_mask=torch.ones_like(ids),
                               output_attentions=True,output_hidden_states=True,return_dict=False)
            # Keep the pooler output too: do not benchmark by dropping original
            # encoder computation merely because the five channels ignore it.
            return value[0],value[3],value[1]
    wrapped=Forward(model).eval()
    token=reference['tokenizer'].cls_token_id
    with torch.no_grad():
        traced=torch.jit.trace(wrapped,torch.full((1,16),token,dtype=torch.long),
            check_inputs=[(torch.full((1,31),token,dtype=torch.long),),
                          (torch.full((1,103),token,dtype=torch.long),),
                          (torch.full((2,64),token,dtype=torch.long),)],strict=True)
    if source_tensors!=tensor_digest(model.state_dict()):
        raise ValueError('export changed source encoder tensors')
    variants={}
    for strategy in strategies:
        if strategy not in ('traced','frozen'): raise ValueError('unknown compiled export strategy')
        target=out/strategy/'bundle';target.mkdir(parents=True,exist_ok=True)
        for path in model_features.weights_files(weights):
            if path.suffix not in ('.bin','.safetensors') and path.name!='config.json':
                shutil.copyfile(path,target/path.name)
        artifact=target/compiled_encoder.WEIGHTS
        module=traced if strategy=='traced' else torch.jit.freeze(traced.eval())
        torch.jit.save(module,str(artifact))
        config=json.loads((Path(weights)/'config.json').read_text())
        marker={'schema':compiled_encoder.SCHEMA,'feature_schema_version':model_features.FEATURE_SCHEMA_VERSION,
                'weight_file':compiled_encoder.WEIGHTS,'weight_sha256':sha256(artifact),
                'tokenizer_file':'tokenizer.json','tokenizer_sha256':sha256(target/'tokenizer.json'),
                'source_encoder_sha256':reference['sha'],'source_tensors_sha256':source_tensors,
                'source_files_sha256':{p.name:sha256(p) for p in model_features.weights_files(weights)},
                'torch_version':torch.__version__,'strategy':strategy,'optimized_execution':False,
                'cls_token_id':reference['tokenizer'].cls_token_id,'sep_token_id':reference['tokenizer'].sep_token_id,
                'source_export':provenance(),'no_task_fit':True,'pooler_preserved':True}
        config[compiled_encoder.MARKER]=marker;write_json(target/'config.json',config)
        head=copy.deepcopy(ensemble.load_head(weights=weights));head['weights_sha256']=model_features.weights_sha(target)
        head['runtime_serialization_source']={'original_encoder_sha256':reference['sha'],**provenance()}
        write_json(out/strategy/'model_head.json',head)
        variants[strategy]={'bundle':str(target),'head':str(out/strategy/'model_head.json'),
                            'bundle_sha256':head['weights_sha256'],'head_sha256':sha256(out/strategy/'model_head.json'),
                            'bundle_bytes':sum(p.stat().st_size for p in target.iterdir()),'marker':marker}
    return variants


def proof(weights,candidate,pairs):
    original=model_features.load_model(weights);original['torch'].set_num_threads(1)
    optimized=model_runtime.load_bundle(candidate);optimized['torch'].set_num_threads(1)
    if optimized['source_encoder_sha256']!=original['sha']:raise ValueError('different source encoders')
    counts={'reference_forwards':0,'runtime_forwards':0}
    def counted(bundle,key):
        forward=bundle['forward']
        def call(ids):
            counts[key]+=1
            return forward(ids)
        bundle['forward']=call
    counted(original,'reference_forwards');counted(optimized,'runtime_forwards')
    left_hash,right_hash=hashlib.sha256(),hashlib.sha256();first=None;tokens=rows=0
    for p in pairs:
        expected=ensemble.feature_table(original,p['model_output'],p['document_text'])
        actual=fast_features.feature_table(optimized,p['model_output'],p['document_text'])
        left,right=canonical(expected),canonical(actual)
        left_hash.update(p['pair_id'].encode()+b'\0'+left+b'\n')
        right_hash.update(p['pair_id'].encode()+b'\0'+right+b'\n')
        if left!=right and first is None:
            first={'pair_id':p['pair_id'],'same_candidate_features':expected[0]==actual[0],
                   'same_token_features':expected[1]==actual[1]}
        tokens+=len(actual[1]);rows+=len(actual[0]['rows'])
    return {'separate_original_optimized_instances':True,'pairs':len(pairs),'answer_tokens':tokens,'candidates':rows,
            'reference_sha256':left_hash.hexdigest(),'runtime_sha256':right_hash.hexdigest(),
            'byte_exact':first is None,'first_val_dev_or_synthetic_mismatch':first,**counts,
            'forward_scope':'answer-window/retrieved-document inputs reused by all candidate spans; not one encoder call per candidate',
            'source_encoder_sha256':original['sha'],'compiled_bundle_sha256':optimized['sha']}


def bench(backend,weights,head,path):
    subprocess.run([sys.executable,str(ROOT/'tools/benchmark_protocol.py'),'--backend',backend,
                    '--weights',str(weights),'--head',str(head),'--output',str(path)],check=True)
    return json.loads(path.read_text())


def run(a):
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    report={'provenance':provenance(),'scope':'same-weight compiled runtime experiment only, no fitting/selection/blind/held',
            'phase':'export before task data access','all_pass':False,'runtime_promoted':False}
    write_json(out/'compiled-runtime.json',report)
    candidates=export(a.weights,out)
    _,val,data=load_registry(a.registry,with_provenance=True)
    dev=development()
    synthetic=[{'pair_id':'compiled-empty-answer','model_output':'','document_text':'Учебный документ.'},
        {'pair_id':'compiled-empty-doc','model_output':'Учебный ответ.','document_text':''},
        {'pair_id':'compiled-unicode','model_output':'Скорее всего деталь 87 готова. Неисправный насос заменён.','document_text':'Деталь 42 готова. Насос исправен.'},
        {'pair_id':'compiled-multiwindow','model_output':'Первый учебный блок. Другой блок с деталью 87. '*150,
         'document_text':'Первый учебный блок. '+'Документ содержит запись о детали 42. '*200}]
    report.update(**data,phase='separate-instance all-val/dev/synthetic exactness and unchanged gate benchmarks',
                  original_head_sha256=sha256(ensemble.DEFAULT_HEAD),candidates=candidates)
    write_json(out/'compiled-runtime.json',report)
    baseline=ensemble.Predictor(a.weights)
    report['original_val']=metrics(val,lambda p:baseline(p['model_output'],p['document_text'])['spans'])
    report['baseline_benchmark']=bench('model',a.weights,ensemble.DEFAULT_HEAD,out/'baseline/bench.json')
    report['lexical_benchmark']=bench('lexical',a.weights,ensemble.DEFAULT_HEAD,out/'lexical/bench.json')
    for strategy,candidate in candidates.items():
        folder=out/strategy
        candidate['proof']=proof(a.weights,candidate['bundle'],val+dev+synthetic)
        predictor=ensemble.Predictor(candidate['bundle'],candidate['head'])
        candidate['actual_val']=metrics(val,lambda p:predictor(p['model_output'],p['document_text'])['spans'])
        candidate['same_raw_val']=candidate['actual_val']==report['original_val']
        candidate['benchmark']=bench('model',candidate['bundle'],candidate['head'],folder/'bench.json')
        # Fresh worker checks that normal offline inference never imports HF or
        # its padding-diagnostic Dynamo path. Not a gate timing measurement.
        code="""import json,sys
from spanver.model_score import verify_model
r=verify_model('Деталь 87 готова.','Деталь 42 готова.',sys.argv[1],sys.argv[2])
print(json.dumps({'transformers_imported':any(k=='transformers'or k.startswith('transformers.')for k in sys.modules),'dynamo_imported':any(k=='torch._dynamo'or k.startswith('torch._dynamo.')for k in sys.modules),'spans':r['spans']}))
"""
        check=subprocess.run([sys.executable,'-c',code,candidate['bundle'],candidate['head']],capture_output=True,text=True,check=True)
        candidate['import_check']=json.loads(check.stdout.splitlines()[-1])
        speed={r['scenario']:r for r in candidate['benchmark']['scenarios']}
        candidate['checks']={'feature_byte_exact':candidate['proof']['byte_exact'],
            'same_raw_val':candidate['same_raw_val'],'no_hf_import':not candidate['import_check']['transformers_imported'],
            'no_dynamo_import':not candidate['import_check']['dynamo_imported'],
            'model_warm1k_session_pass':speed['answer-1000'].get('session_passed')is True,
            'model_cold50k_le_1':speed['answer-50000'].get('cold_seconds',float('inf'))<=1.,
            'all_frozen_warm_pass':candidate['benchmark']['all_pass']}
        candidate['promotable']=all(candidate['checks'].values())
        report['candidates']=candidates
        write_json(out/'compiled-runtime.json',report)
    report.update(phase='completed same-weight experiment',all_pass=True,
        all_pass_scope='export/proof/measurements completed, not speed/promotion; per-candidate checks authoritative')
    write_json(out/'compiled-runtime.json',report)
    return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',default='models/rubert-tiny2');p.add_argument('--registry',default='out/data')
    p.add_argument('--out',default='out/runtime-lab');a=p.parse_args(argv)
    if os.environ.get('GITHUB_ACTIONS')!='true' or os.environ.get('SPANVER_ACCEPTANCE'):
        p.error('CI only, no local/protected measurements or exports')
    try:return run(a)
    except Exception as error:
        import traceback
        path=Path(a.out)/'compiled-runtime.json'
        report=json.loads(path.read_text())if path.exists()else{'provenance':provenance()}
        report.update(all_pass=False,error_type=type(error).__name__,error=str(error),traceback=traceback.format_exc()[-9000:])
        write_json(path,report);raise


if __name__=='__main__':raise SystemExit(main())
