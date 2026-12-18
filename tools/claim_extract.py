"""Offline FP16 packing and one-example-at-a-time CPU inference on TRAIN/val."""
from pathlib import Path
import json
import shutil
from time import perf_counter
from spanver.claim_inference import NLI, tasks
from tools.check_ranks import read

# Upstream cointegrated/rubert-base-cased-nli-threeway, revision
# 920cbb52ef830e94461bf141ec2119979b6049e2, safetensors only.
def pack(src,dest):
    from safetensors.torch import load_file, save_file
    dest.mkdir(exist_ok=True,parents=True)
    for name in ('config.json','tokenizer.json','tokenizer_config.json','special_tokens_map.json','vocab.txt'):
        shutil.copyfile(src/name,dest/name)
    values = load_file(str(src/'model.safetensors'))
    half = {k:v.half() if v.is_floating_point() else v for k,v in values.items()}
    save_file(half,str(dest/'model.safetensors'),metadata={'format':'pt'})
    print('packed bytes',sum(x.stat().st_size for x in dest.iterdir()),flush=True)

def main():
    start = perf_counter()
    path = Path('out/nli-half')
    if not (path/'model.safetensors').is_file():
        pack(Path('out/nli-raw'),path)
    nli = NLI(str(path))
    train = [r for r in read('train') if r['source_dataset'] in ('gold_v3','mfava_train_v3')]
    rows = train + read('val')
    print('ready',nli.engine,round(perf_counter()-start,2),flush=True)
    # Dynamic quantization depends on batch ranges. Predict exactly as at runtime.
    for stage in ('whole','parts'):
        target = Path('out/claim-'+stage+'.jsonl')
        done = len(target.read_text('utf8').splitlines()) if target.is_file() else 0
        t = perf_counter()
        with target.open('a',encoding='utf8') as f:
            for i,r in enumerate(rows):
                if i<done:
                    continue
                result=[]
                a,d = r['model_output'],r['document_text']
                for j,(l,h,p,s) in enumerate(tasks(a,d)):
                    if (stage=='whole')!=(j==0):
                        continue
                    result.append((l,h,*nli.batch([nli.encode(p,s)])[0]))
                print(json.dumps((r['pair_id'],result)),file=f,flush=True)
                if i in (0,10,700) or i%50==49:
                    print(stage,i+1,round(perf_counter()-t,2),flush=True)

if __name__=='__main__':
    main()
