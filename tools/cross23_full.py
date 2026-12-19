"""A plus alternate calibration partition for the extra 440/441-row control."""
import numpy as np
from tools.cross23_fit import OUT,cache,read,fit,store
def main():
    with np.load(OUT/'23-regions.npz',allow_pickle=False) as f:
        X,Y,w,i,lr=[f[name] for name in ('X','Y','w','i','lr')]
    only=i<701;ids=i[only];x=X[only].astype(float);coords=lr[only].tolist();scores=[]
    for b in read(OUT/'22-split.json'):
        use=np.isin(i,b['train']+b['t'])|(~only)
        assert not set(i[use])&set(b['c'])
        model=fit(X[use].astype(float),Y[use],w[use]*np.where(only[use],1.,.075))
        values=[]
        for avg,dev,bias,coef in model:
            q=bias+np.clip((x-avg)/dev,-4.,4.)@coef
            values.append(1/(1+np.exp(-np.clip(q,-32,32))))
        scores.append(np.array(values).T)
    result=[[[coords[j],[round(p,7) for p in scores[k][j]]] for j in np.flatnonzero(ids==idx)] for k,idx,_ in cache('cross23-c')]
    store('post23-full-c',result)
    print('alternate',len(result))
if __name__=='__main__':main()
