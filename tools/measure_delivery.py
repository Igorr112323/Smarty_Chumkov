"""Measure actual verifier calls on generated sentences. No reference corpus access."""
import json
import math
import platform
import sys
from time import perf_counter
from pathlib import Path

def mixtures():
    from spanver.share_calibration import estimate
    gold = ["Музей открыт.", "Поезд прибыл.", "Мост построен.", "Осень наступила."]
    novel = ["Выставка закрывается.", "Корабль отплыл.", "Во дворе сад.", "На улице снег."]
    para = ["Двери музея открыты.", "Состав уже здесь.", "Строительство моста завершилось.", "Пришла осень."]
    out = []
    for k in range(5):
        for shift in range(4):
            seq = [i % 4 for i in range(shift, shift+4)]
            pred, meta = estimate(" ".join(novel[i] if j < k else gold[i] for j,i in enumerate(seq)), " ".join(gold))
            out.append(dict(target=k/4, shift=shift, pred=pred, raw=meta['ai_share_raw']))
    return dict(rows=out, mae=sum(abs(r['pred']-r['target']) for r in out)/len(out),
                paraphrase_signal=estimate(" ".join(para), " ".join(gold))[0],
                scope="copy versus new sentences, not authorship")

def run(mode, weights='models/rubert-tiny2'):
    start = perf_counter()
    from tools.benchmark_protocol import fixture
    from spanver.module import verify
    result = dict(python=platform.python_version(), platform=platform.system(), mode=mode, timings=[])
    file = Path('out') / ('delivery-' + mode + '.json')
    def save():
        file.write_text(json.dumps(result, indent=2)+'\n', 'utf8', newline='\n')
    predict = verify
    if mode == 'model':
        from spanver.model_score import verify_model
        def predict(a, d):
            return verify_model(a, d, weights)
    result['import_seconds']=perf_counter()-start
    for n, m, bound in ((1000,1000,.03),(50000,1000,1),(50000,50000,1),(2000000,1000,60),(2000000,2000000,60)):
        doc, ans = fixture(n), fixture(m)
        times = []
        row = dict(document=n, answer=m, bound=bound, samples=times)
        result['timings'].append(row)
        for _ in range(3):
            t = perf_counter()
            prediction = predict(ans, doc)
            times.append(round(perf_counter()-t,6))
            assert prediction['meta']['answer_len']==m
            save()
            if times[-1] > 2*bound and n>=50000:
                break
        row['passed'] = len(times)==3 and max(times[1:])<=bound
        print(row, flush=True)
        save()
        if max(times)>2 and n==50000 and m==50000:
            result['stop']='slow 50k case, no assertion for 2M'
            break
    if mode=='model':
        from spanver.model_features import load_model, answer_token_features
        bundle = load_model(weights)
        a=fixture(3000)
        rows=answer_token_features(bundle,a,fixture(2000))
        result['features'] = dict(n=len(rows),expected=len(bundle['tokenizer'](a,add_special_tokens=False)['input_ids']),
            valid=all(0<=r['start']<=r['end']<len(a) and len(r['values'])==5 and all(map(math.isfinite,r['values'])) for r in rows))
    result['mixtures']=mixtures()
    save()

if __name__=='__main__':
    assert sys.argv[1] in ('model','lexical')
    run(*sys.argv[1:])
