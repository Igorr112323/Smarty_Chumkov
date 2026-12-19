"""Do not reuse development feature arrays. Verify all examples with the exported predictor."""
import json
import hashlib
from pathlib import Path
from time import perf_counter
from tools.check_ranks import read
from tools.extent_predict import Predictor, DEFAULT
from spanver.measurement import measure

def main():
    val=read('val')
    start=perf_counter()
    gate=Predictor('models/rubert-tiny2')
    gate.bundle['torch'].set_num_threads(2)
    init=perf_counter()-start
    predicted=[]
    times=[]
    for row in val:
        a,d=row['model_output'],row['document_text']
        start=perf_counter()
        result=gate(a,d)
        times.append(perf_counter()-start)
        spans=result['spans']
        assert result['meta']['n_spans']==len(spans)
        assert result['answer_risk']==round(max((s['risk'] for s in spans),default=0.),4)
        assert 0<=result['ai_share']<=1
        assert all(0<=s['risk']<=1 and 0<=s['confidence']<=1 and s['type'] for s in spans)
        predicted.append(spans)
    final=measure(val,predicted)
    final.update(head_sha256=hashlib.sha256(DEFAULT.read_bytes()).hexdigest(),head_bytes=DEFAULT.stat().st_size,
        init_seconds=init,median_seconds=sorted(times)[len(times)//2],total_seconds=sum(times),max_seconds=max(times))
    Path('out/replay.json').write_text(json.dumps(final,indent=2)+'\n','utf8',newline='\n')
    print(final,flush=True)

if __name__=='__main__':
    main()
