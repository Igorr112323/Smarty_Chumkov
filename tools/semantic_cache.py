"""Collect only per-example hidden states of the fixed local encoder."""
from time import perf_counter
import numpy as np
from spanver.semantic_gap import vectors
from spanver.model_features import load_model
from tools.claim_study import examples

def main():
    start=perf_counter()
    b=load_model('models/rubert-tiny2')
    b['torch'].set_num_threads(2)
    coords=[]
    inputs=[]
    for i,r in enumerate(examples()):
        for (l,h),v in vectors(b,r['model_output'],r['document_text']):
            coords.append([i,l,h])
            inputs.append(v)
        if i%100==0 or i==700:
            print(i+1,len(inputs),round(perf_counter()-start,1),flush=True)
    np.savez('out/semantic-gap.npz',owner=np.array(coords),inputs=np.array(inputs))
if __name__=='__main__':
    main()
