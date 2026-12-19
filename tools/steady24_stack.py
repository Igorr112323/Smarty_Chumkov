"""Compose up to one rule per disjoint treatment group with the preregistered score."""
from tools.steady24_select import development,Search,cache,read,OUT,validate,dump,show,store,criterion,compare
from tools.steady24_patch import GROUPS,optimize
from spanver.steady24_stack import history,collect,apply,next_stage
def main():
    m,inputs=development()
    champion=read(OUT/'24-residual.json')['plans']['winner']
    patch,pre=history(champion['cfg'])
    source=patch['source']
    base=cache('24-blend-'+source)
    group=[cache('24-val-'+n) for n in GROUPS[source]]
    pred=cache('24-coverage')
    seq=[]
    for j,(k,i,u,z) in enumerate(inputs):
        item=m.rows[i]
        seq.append(collect(item['model_output'],item['document_text'],z,base[j],
                           [v[j] for v in group],pred[str((u,i))],patch))
    store('24-stack-val',seq)
    plans={'reference':champion}
    total=0
    for key,ops in [('position',('restore','complete','localize')),
            ('admission',('include','finish','include-short')),('extra',('extra','paired'))]:
        if any(t['action'] in ops for t in pre):continue
        search=Search(m,inputs)
        parent=champion['cfg']
        step=[next_stage(o,parent,ops) for o in seq]
        optimize(search,step,parent,'stack')
        total+=search.count
        validate(m,inputs,{source:seq},apply,search.plans)
        for action in ops:
            if 'action-'+action in search.plans:plans['action-'+action]=search.plans['action-'+action]
        if search.plans:
            current=search.plans['winner']
            def rank(z):return criterion(z['val'],z['mirror'],z['cfg'])
            if rank(current)<rank(champion):champion=current
        plans['stage-'+key]=champion
        print(key,[(x['raw'][:3],round(x['span'],5),round(x['token'],5),round(x['token_fpr'],5)) for x in (champion['val'],champion['mirror'])],flush=True)
    plans['winner']=champion
    dump(OUT/'24-stack.json',dict(trials=total,plans=plans))
if __name__=='__main__':main()
