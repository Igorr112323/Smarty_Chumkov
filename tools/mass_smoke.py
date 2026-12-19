"""Exercise the packaged predictor on independent text and compare all paths."""
import json
from tools.mass_predict import Predictor,settings

def main():
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    p=Predictor(stage=3)
    p.load()
    results=[]
    for j in (0,1,2,3,None):
        p.policy=settings(j)
        if p.policy['weight'] and not p.fresh:
            import gzip
            from tools.claim_predict import DIR
            p.fresh=json.loads(gzip.decompress((DIR/'mass-bag-all.json.gz').read_bytes()))['states']
        r=p(a,d)
        assert r['meta']['backend']=='mass-'+str(p.policy['stage'])
        assert all(0<=s['start']<=s['end']<len(a) and 0<=s['risk']<=1 for s in r['spans'])
        assert p(d,d)['spans']==[]
        print(j,r['meta']['backend'],len(r['spans']),flush=True)
        results.append(r['spans'])
    assert results[-1]==results[p.policy['stage']]

if __name__=='__main__':
    main()
