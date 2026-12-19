import numpy as np
import time
from tools.window_data import data
from tools.prec_fit import features,OUT
from spanver.prec_latent import Latent,tasks
def main():
    model=Latent()
    rows=data()[:701]
    x=features('main')
    assert x['ids'][:701].tolist()==[r['pair_id'] for r in rows]
    out=[]
    start=time.time()
    for i in range(0,len(rows),24):
        pairs=[t for r in rows[i:i+24] for t in list(tasks(r['model_output'],r['document_text']))[1::3]]
        out.extend(model.embed(pairs))
        assert len(out)==np.sum(x['idx']<min(i+24,701))
        print(i,len(out),round(time.time()-start,2),flush=True)
    np.savez_compressed(OUT/'prec-latent.npz',z=np.asarray(out),idx=x['idx'][x['idx']<701])
if __name__=='__main__':
    main()
