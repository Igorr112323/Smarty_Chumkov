"""Research refit for unseen files only. Its weights are NOT inputs to fold scores."""
from tools.veto28_fit import rows,load,OUT,read,dump,fit
import numpy as np
import gzip,json
from pathlib import Path
def main():
    ds=rows()[:551];y=np.asarray([bool(r['spans']) for r in ds],float)
    actual=set();report={}
    for source in [25,26]:
        pred=read(OUT/f'{source}-coords.json')
        for key in ('t','c'):
            clean={i for i,p in enumerate(pred[key]) if p and not y[i]}
            actual.update(clean)
            report[str(source)+'-'+key]=len(clean)
    report.update(unique_clean=len(actual),total=len(ds),positives=int(y.sum()),for_new_documents_only=True)
    assert [report[k] for k in ('25-t','25-c','26-t','26-c')]==[111,113,109,108]
    F=load()
    for typ in ['plain','hard','mask']:
        model=fit(F,y,list(range(len(ds))),actual,typ)
        with gzip.GzipFile('tools/veto28_'+typ+'.json.gz','wb',mtime=0) as f:
            f.write(json.dumps(model,separators=(',',':'),allow_nan=False).encode())
    dump(OUT/'28-full.json',report)
    print(report,flush=True)
if __name__=='__main__':main()
