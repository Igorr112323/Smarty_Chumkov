import json,gzip
from tools.pivot_prepare import rows,store,cache,read,OUT
from tools.pivot_fit import build
from spanver.pivot_geometry import regions,propose
def main(rotated=False):
    data=rows();features=cache('features');hard=cache('hard');terra=cache('terra')
    with gzip.open('tools/pivot_lm.json.gz','rt',encoding='utf8') as f:
        lm=json.load(f)
    values={}
    for r in read(OUT/'22-split.json'):
        models=[build(r['train'],data,features,samples,tag) for samples,tag in [
             (hard,'all'),(hard,'extra'),(terra,'extra'),(hard+terra,'extra')]]
        for i in (r['c'] if rotated else list(range(551,701))+r['t']):
            row=data[i]
            a=row['model_output']
            vals=regions(a,row['document_text'],features[i][1],lm,models)
            values[str((r['k'],i))]=propose(a,vals)
        print(r['k'],len(values),flush=True)
    for tag in (('c',) if rotated else ('v','t')):
        store('regions-'+tag,[values[str((k,i))] for k,i,p in cache(tag)])
if __name__=='__main__':main()
