"""The encoder sees only document and answer strings from development data."""
from tools.pivot_prepare import rows,OUT
from spanver.veto28_mask import Masked
import numpy as np
def main():
    model=Masked()
    X=[]
    for i,row in enumerate(rows()):
        X.append(model.one(row['model_output'],row['document_text']))
        if i%75==0:print(i,flush=True)
    X=np.stack(X)
    assert X.shape==(701,108) and np.isfinite(X).all()
    np.save(OUT/'28-mask.npy',X,allow_pickle=False)
    print(X.shape,flush=True)
if __name__=='__main__':main()
