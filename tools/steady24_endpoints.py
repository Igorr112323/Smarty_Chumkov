"""Apply one endpoint change to the val-selected stack. No data outside val are scored."""
from tools.steady24_patch import development,Search,cache,read,OUT,GROUPS,optimize,validate,dump,show,store
from spanver.steady24_endpoints import features,emit
def main():
    m,inputs=development();search=Search(m,inputs)
    parent=read(OUT/'24-stack.json')['plans']['winner']['cfg']
    source=parent['source'];base=cache('24-blend-'+source)
    group=[cache('24-val-'+n) for n in GROUPS[source]]
    stack=cache('24-stack-val');cov=cache('24-coverage')
    seq=[features(m.rows[i]['model_output'],m.rows[i]['document_text'],stack[j],parent,base[j],
                  [v[j] for v in group],cov[str((u,i))]) for j,(k,i,u,z) in enumerate(inputs)]
    optimize(search,seq,parent,'endpoints')
    validate(m,inputs,{source:seq},emit,search.plans)
    dump(OUT/'24-endpoints.json',dict(trials=search.count,plans=search.plans))
    show('endpoints',search.plans['winner'])
if __name__=='__main__':main()
