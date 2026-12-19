"""Measure a loaded verifier end-to-end. No output cache and no network."""
from pathlib import Path
import json
from time import perf_counter
from tools.short_latency import text
from tools.benchmark_protocol import fixture
from tools.claim_predict import Predictor
from tools.compact_predict import Predictor as Fast

def cases():
    yield 'protocol',[(fixture(1000),fixture(1000)) for i in range(7)]
    yield 'numbers',[(text(52),text(50)) for i in range(7)]
    yield 'distinct',[(text(i),text(50)) for i in range(53,60)]
    yield 'free_text',[(('Город построил новое предприятие в '+str(i)+' году. '+text(52))[:1000],text(50))
                       for i in range(2014,2021)]

def main():
    report = {}
    for label,c in [('compact',Fast),('quality',Predictor)]:
        start = perf_counter()
        model = c()
        records = {}
        report[label] = records
        # First real call includes encoder initialization if this path needs it.
        prediction = model(('План полностью пересмотрен. '+text(52))[:1000],text(50))
        records['cold'] = perf_counter()-start
        for name,pairs in cases():
            times,backends,spans = [],[],[]
            for a,d in pairs:
                assert len(a)==len(d)==1000
                start = perf_counter()
                r = model(a,d)
                times.append(round(perf_counter()-start,7))
                assert all(0<=s['start']<=s['end']<len(a) and 0<=s['risk']<=1 for s in r['spans'])
                backends.append(r['meta']['backend'])
                spans.append(len(r['spans']))
            records[name]=dict(samples=times,backend=backends,counts=spans)
            print(label,name,max(times),flush=True)
    Path('out/claim-speed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
if __name__=='__main__':
    main()
