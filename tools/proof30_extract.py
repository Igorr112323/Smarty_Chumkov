from spanver.proof30_signal import compute
from spanver.prec_evidence import Bilingual
from tools.pivot_prepare import rows,store
def main():
    ds=rows();model=Bilingual();res=[]
    for i in range(0,len(ds),16):
        batch=[(r['model_output'],r['document_text']) for r in ds[i:i+16]]
        res.extend(compute(batch,model))
        if i%80==0:print(i,flush=True)
    assert len(res)==len(ds)==701
    print(len(res),sum(map(len,res)),flush=True)
    store('30-evidence',res)
if __name__=='__main__':main()
