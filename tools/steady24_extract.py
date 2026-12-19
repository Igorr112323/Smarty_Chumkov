"""Build pure text features. Do not load candidate coordinates or annotated spans."""
from tools.pivot_prepare import rows,OUT
from spanver.steady24_context import Contrast
import numpy as np
def main(aux=False):
    from tools.pivot_prepare import cache
    examples=[(r['model_output'],r['document_text']) for r in (cache('aux24') if aux else rows())]
    assert len(examples)>0 and (aux or len(examples)==701)
    model=Contrast()
    rec=[]
    for j in range(0,len(examples),50):
        rec.extend(model.encode(examples[j:j+50]))
        print('extracted',len(rec),flush=True)
    lr,f,z=zip(*rec)
    X=np.vstack(f).astype('f2');D=np.stack(z).astype('f2')
    assert np.isfinite(X).all() and np.isfinite(D).all()
    np.savez_compressed(OUT/('24-aux.npz' if aux else '24-contrast.npz'),lr=np.vstack(lr),x=X,d=D,size=list(map(len,lr)))
    print('shapes',X.shape,D.shape)
if __name__=='__main__':
    import sys
    main('--aux' in sys.argv)
