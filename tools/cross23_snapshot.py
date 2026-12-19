"""Rebuild signals on val, the historical folds, and the reversed folds."""
from tools.cross23_rotate import cache,store,read,OUT,rows,examples,books,FAMILIES
from spanver.cross23_view import observe
from pathlib import Path
def main():
    ds=rows();features=cache('features')
    for tag in ('v','t','c'):
        rules=books(FAMILIES)
        if tag=='c':
            raw=cache('repeat23-points')
            heads=read(OUT/'23-heads.json')
            for fam,values in read(OUT/'23-cuts.json').items():
                for key,cuts in values.items():rules[fam][key]['cuts']=cuts
            ref=read(OUT/'23-rotated-coords.json')
        else:
            raw=cache(tag)
            heads=read(Path('tools/pivot_rescue_heads.json'))
            ref=read(OUT/'22-pool-coords.json')
        out=[]
        for k,i,e,r,f in examples(ds,tag,raw,features,rules,heads):
            v=observe(e,r,f)
            if tag!='v':
                for n in ('safe','robust'):
                    assert list(map(list,v[n]))==ref[n][i],(n,i)
            out.append([k,i,v])
        store('cross23-'+tag,out)
        print(tag,len(out),flush=True)
if __name__=='__main__':main()
