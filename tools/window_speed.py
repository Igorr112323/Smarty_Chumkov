"""Paired CPU latency before/after memoization. Misses and hits separately."""
import json
from pathlib import Path
from time import perf_counter
from tools.benchmark_protocol import fixture
from tools.short_latency import text
from spanver.model_runtime import ensemble_predictor
from spanver.model_score import verify_model, HEAD_FILE

def main():
    weights = 'models/rubert-tiny2'
    t = perf_counter()
    predictor = ensemble_predictor(weights,HEAD_FILE)
    out = dict(init=perf_counter()-t)
    assert predictor is not None
    for name,a,d in [('protocol',fixture(1000),fixture(1000)), ('numbers',text(52),text(50))]:
        assert len(a)==len(d)==1000
        times = {}
        expected = None
        for label in ('fresh','repeat'):
            samples = []
            for _ in range(5):
                if label=='fresh':
                    predictor._recent = None
                t = perf_counter()
                result = verify_model(a,d,weights)
                samples.append(round(perf_counter()-t,7))
                assert result['meta']['inference_cache_hit']==(label=='repeat')
                record = json.dumps([result[k] for k in ('spans','ai_share','answer_risk')],sort_keys=True)
                if expected is None:
                    expected = record
                assert record==expected
                result['spans'].append({'mutated':True})
            times[label] = samples
        out[name] = times
        print(name,times,flush=True)
    misses=[]
    for i in range(53,58):
        a, d = text(i),text(50)
        t = perf_counter()
        r = verify_model(a,d,weights)
        misses.append(round(perf_counter()-t,7))
        assert not r['meta']['inference_cache_hit']
    out['distinct'] = misses
    print(misses)
    Path('out/windows-speed.json').write_text(json.dumps(out,indent=2)+'\n','utf8')

if __name__=='__main__':
    main()
