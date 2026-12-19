"""Omission head and conditional selection on development only."""
from tools.steady24_patch import development,Search,cache,read,OUT,GROUPS,optimize,validate,dump,show,store
from spanver.steady24_residual import features,emit
def main():
    m,inputs=development();search=Search(m,inputs)
    parent=read(OUT/'24-patch.json')['plans']['winner']['cfg']
    source=parent['source'];base=cache('24-blend-'+source)
    group=[cache('24-val-'+n) for n in GROUPS[source]];seq=[]
    pred=cache('24-coverage')
    for j,(k,i,u,z) in enumerate(inputs):
        item=m.rows[i]
        seq.append(features(item['model_output'],item['document_text'],z,base[j],[v[j] for v in group],pred[str((u,i))],parent))
    store('24-residual-val',seq)
    optimize(search,seq,parent,'residual')
    validate(m,inputs,{source:seq},emit,search.plans)
    dump(OUT/'24-residual.json',dict(trials=search.count,plans=search.plans))
    show('residual',search.plans['winner'])
if __name__=='__main__':main()
