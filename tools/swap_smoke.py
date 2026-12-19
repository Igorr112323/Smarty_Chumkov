"""Smoke test the packaged, offline predictor and its identity fast path."""
import json,sys,gc
from tools.swap_predict import Predictor

def main():
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    for mode in sys.argv[1:] or ['budget/priority','transfer/return-science','committee/stable','curve/overall']:
        p=Predictor(mode)
        r=p(a,d)
        assert r['meta']['backend']=='study21-'+mode
        assert all(0<=s['start']<=s['end']<len(a) and 0<=s['risk']<=1 for s in r['spans'])
        assert p(d,d)['spans']==[]
        print(mode,[(s['start'],s['end']) for s in r['spans']],flush=True)
        del p
        gc.collect()
if __name__=='__main__':
    main()
