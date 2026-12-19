"""Consensus ablations with the shared validation rule."""
from tools.steady24_select import development,Search,validate,cache,store,dump,OUT,show,compare,read
from spanver.steady24_blend import combine
from spanver.steady24_vote import emit
GROUPS={'full':['base','rbr','tydi','both'],'two':['base','both'],'transfer':['rbr','tydi']}
def main():
    m,inputs=development()
    search=Search(m,inputs)
    old=read(OUT/'24-vote.json')['plans']['winner']['cfg']
    prior={name:cache('24-val-'+name) for name in GROUPS['full']}
    records={}
    for name,sources in GROUPS.items():
        seq=[]
        for j,(k,i,u,z) in enumerate(inputs):
            ds=m.rows[i]
            seq.append(combine(ds['model_output'],ds['document_text'],z,[prior[t][j] for t in sources]))
        records[name]=seq
        store('24-blend-'+name,seq)
        search.sweep(name,seq,method='blend')
        show(name,search.plans['source-'+name])
    validate(m,inputs,records,emit,search.plans)
    for name,items in prior.items():
        cfg=dict(old,source=name)
        search.plans['same-'+name]=compare(m,inputs,[emit(x,cfg) for x in items],cfg)
    dump(OUT/'24-blend.json',dict(trials=search.count,plans=search.plans))
    show('ensemble',search.plans['winner'])
if __name__=='__main__':main()
