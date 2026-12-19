"""Quarter-step source mixtures and an offline five-channel encoder probe."""
from pathlib import Path
import hashlib
import json
import math
import os
import statistics
from tools.replay34 import development, dump
from tools.calibrate_ai_share import mixtures
from spanver.share_calibration import copy_novelty,fit,predict,estimate


def calibrate():
    _,val,_=development()
    train=[json.loads(line) for line in Path('out/data/train.jsonl').read_text('utf-8').splitlines()]
    def make(rows,role):
        pairs=[]
        for r in mixtures(rows,role):
            text='\n'.join(c['text'] for c in r['components'])
            raw=copy_novelty(text,r['document'])
            pairs.append(dict(group=r['group'],target=r['share'],raw=raw,shipped=estimate(text,r['document'])[0]))
        return pairs
    a=make(train,'train')
    b=make(val,'val')
    curve=fit([(r['raw'],r['target']) for r in a])
    for row in b:
        row['fitted']=predict(row['raw'],payload=curve)
    mae=statistics.mean(abs(r['shipped']-r['target']) for r in b)
    print('curve',curve,'MAE',mae,flush=True)
    examples=[('Срок доставки составляет пять дней.','Заказ доставят за пять дней.'),
              ('Рейс отправляется в полдень.','Время отправления рейса — 12 часов дня.')]
    stress = [dict(document=d,paraphrase=t,score=estimate(t,d)[0]) for d,t in examples]
    dump('share.json',dict(definition='fraction of response-source sentence units',authorship_verified=False,
                           train=a,val=b,curve=curve,shipped_mae=mae,paraphrase=stress))


def probe():
    if os.environ.get('ORT_DLL_PATH') and hasattr(os,'add_dll_directory'):
        handle=os.add_dll_directory(os.environ['ORT_DLL_PATH'])
    from spanver.model_features import ATTENTION_FEATURES,load_model,answer_token_features
    from spanver.model_score import verify_model
    import importlib.metadata as im
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name
    from time import perf_counter
    directory=Path('models/rubert-tiny2')
    sizes={}
    files=set()
    def visit(name):
        key=canonicalize_name(name)
        if key in sizes:
            return
        dist=im.distribution(name)
        disk=0
        for entry in dist.files:
            path=dist.locate_file(entry)
            if path not in files and path.is_file():
                files.add(path)
                disk+=path.stat().st_size
        sizes[key]=[dist.version,disk]
        for dep in dist.requires or []:
            req=Requirement(dep)
            if req.marker is None or req.marker.evaluate():
                visit(req.name)
    visit('torch')
    visit('transformers')
    doc='Рейс отправляется в 17 часов. Цена билета составляет 120 рублей.'
    ans='Рейс отправляется в 19 часов. Цена билета составляет 120 рублей.'
    b=load_model(directory)
    tokens=answer_token_features(b,ans,doc)
    assert tokens and all(len(t['values'])==5 and all(map(math.isfinite,t['values'])) for t in tokens)
    samples=[]
    for k in range(4):
        # Vary inputs to avoid reusing the previous inference.
        tic=perf_counter()
        result=verify_model(ans.replace('19',str(19+k)),doc,str(directory))
        samples.append(dict(seconds=perf_counter()-tic,result=result))
    assets=[dict(name=p.name,bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
            for p in sorted(directory.iterdir()) if p.is_file()]
    total=sum(x['bytes'] for x in assets)
    libraries=sum(e[1] for e in sizes.values())
    print('libraries',libraries,'weights+config',total,flush=True)
    dump('encoder.json',dict(channels=ATTENTION_FEATURES,answer=ans,document=doc,
                             tokens=tokens,samples=samples,asset_manifest=assets,encoder_bytes=total,
                             bundle_sha=b['sha'],dependencies=sizes,library_bytes=libraries))


if __name__=='__main__':
    calibrate()
    probe()
