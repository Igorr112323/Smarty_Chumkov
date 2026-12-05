"""Offline clean-extraction model CLI smoke on the delivered ZIP + encoder.

No training and no corpora. Tests the real CLI from outside checkout with all
socket connections denied; input/output identity is checked against runtime.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from spanver import ensemble, model_features
from tools.protocol_common import provenance, sha256, write_json

BOOTSTRAP='''
import socket, runpy, sys

def denied(*args, **kwargs):
    raise RuntimeError('network forbidden in offline model delivery smoke')
socket.socket.connect=denied
socket.socket.connect_ex=denied
socket.create_connection=denied
sys.argv=['spanver','verify','--backend','model','--weights','weights','--answer','Завод изготовил 84 прибора.','--document','Завод изготовил 39 приборов.']
runpy.run_module('spanver',run_name='__main__')
'''


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',required=True);p.add_argument('--weights',default='models/rubert-tiny2');p.add_argument('--out',default='out/model-delivery')
    a=p.parse_args(argv);out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    head=ensemble.load_head(weights=a.weights)
    expected=ensemble.Predictor(a.weights)('Завод изготовил 84 прибора.','Завод изготовил 39 приборов.')
    with tempfile.TemporaryDirectory() as folder:
        directory=Path(folder)
        with zipfile.ZipFile(a.package) as archive:archive.extractall(directory)
        for source in model_features.weights_files(a.weights):
            (directory/'weights').mkdir(exist_ok=True)
            shutil.copyfile(source,directory/'weights'/source.name)
        env={k:v for k,v in os.environ.items()if k not in ('PYTHONPATH','PYTHONHOME')}
        result=subprocess.run([sys.executable,'-c',BOOTSTRAP],cwd=directory,env=env,capture_output=True,text=True,timeout=90)
        actual=json.loads(result.stdout) if result.returncode==0 else {}
        matches=actual.get('spans')==expected['spans'] and actual.get('ai_share')==expected['ai_share']
        report={'provenance':provenance(),'scope':'Offline delivered ensemble CLI, external frozen encoder; not held quality acceptance',
                'source_package_sha256':sha256(a.package),'head_sha256':sha256(ensemble.DEFAULT_HEAD),
                'weights_sha256':model_features.weights_sha(a.weights),'returncode':result.returncode,
                'stdout':result.stdout,'stderr':result.stderr,'same_as_runtime':matches,'outside_checkout':True,
                'network_denied':True,'backend':'ensemble','all_pass':bool(result.returncode==0 and matches)}
    write_json(out/'model-delivery.json',report)
    shutil.copyfile(ensemble.DEFAULT_HEAD,out/'model_head.json')
    weights_archive=out/'weights.zip'
    with zipfile.ZipFile(weights_archive,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as archive:
        for source in model_features.weights_files(a.weights):archive.write(source,source.name)
    write_json(out/'model_provenance.json',{'provenance':provenance(),'head':{'sha256':sha256(ensemble.DEFAULT_HEAD),'training_source':head['training_source'],
        'training_data_sha256':head['training_data_sha256'],'model_parameters':head['model_parameters']},
        'encoder_bundle_sha256':head['weights_sha256'],'feature_schema_version':head['feature_schema_version'],
        'complete_runtime_provenance':False,'held_inference_authorized':False,'model_delivery_verified':report['all_pass']})
    (out/'SHA256SUMS').write_text(''.join(f'{sha256(path)}  {path.name}\n'for path in (out/'model_head.json',weights_archive,out/'model_provenance.json')),encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2));return int(not report['all_pass'])


if __name__=='__main__':raise SystemExit(main())
