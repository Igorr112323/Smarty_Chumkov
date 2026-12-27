"""Fresh process for a development-only engineering comparison. No registered speed fixtures."""
import json,sys,os,time,hashlib
from pathlib import Path
def main():
    sys.path.insert(0,os.getcwd())
    from spanver.module import verify as _legacy
    a,d=json.load(sys.stdin)
    assert type(a)==type(d)==str
    def seal(r):
        v=dict(r,meta={k:z for k,z in r['meta'].items() if k!='elapsed_ms'})
        return hashlib.sha256(json.dumps(v,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    t0=time.perf_counter_ns()
    from spanver.product import verify
    first=verify(a,d,backend='compact')
    cold=time.perf_counter_ns()-t0
    obs=seal(first)
    intervals=[]
    for _ in range(5):
        tic=time.perf_counter_ns()
        y=verify(a,d,backend='compact')
        intervals.append(time.perf_counter_ns()-tic)
        if seal(y)!=obs:raise AssertionError('output change during trial')
    print(json.dumps(dict(method=first['meta']['method'],cold_ns=cold,warm_ns=intervals,
        median_ns=sorted(intervals)[2],longest=max(len(a),len(d)),lengths=[len(a),len(d)],
        source=hashlib.sha256(a.encode()+b'\x00'+d.encode()).hexdigest(),answer=obs,
        worker=sys.version.split()[0])))
if __name__=='__main__':main()
