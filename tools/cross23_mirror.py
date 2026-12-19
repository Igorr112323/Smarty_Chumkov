"""Construct paired validation profiles of two equally honest fits for the same target block."""
from tools.cross23_rotate import rows,prepare,read,OUT,cache,store,examples,FAMILIES,books
from spanver.cross23_view import observe

def main():
    ds=rows()
    split=[dict(f,v=list(range(551,701))) for f in read(OUT/'22-split.json')]
    raw,log=prepare(ds,split,'t','v',False)
    assert log==read(OUT/'23-repeat.json')['calibration']
    rules=books(FAMILIES)
    for fam,values in read(OUT/'23-cuts.json').items():
        for key,cuts in values.items():rules[fam][key]['cuts']=cuts
    heads=read(OUT/'23-heads.json')
    features=cache('features')
    out=[[k,i,observe(e,r,f)] for k,i,e,r,f in examples(ds,'v',raw['v'],features,rules,heads)]
    store('cross23-mirror',out)
    print('val mirror',len(out))
if __name__=='__main__':main()
