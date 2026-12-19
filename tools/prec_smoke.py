"""Offline smoke checks on independent text. No labels from the study are needed."""
import gc,sys
from tools.prec_predict import Predictor
def main():
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    for name in (sys.argv[1:] or ['baseline','a/precision','b/cheap-0','b/augmented','c/local','d/latent','e/contrast']):
        p=Predictor(name)
        r=p(a,d)
        assert all(0<=s['start']<=s['end']<len(a) and 0<=s['risk']<=1 for s in r['spans'])
        assert p(d,d)['spans']==[]
        assert r['meta']['backend']==('mass-2' if name=='baseline' else 'study20-'+name)
        print(name,[(s['start'],s['end']) for s in r['spans']],flush=True)
        del p
        gc.collect()
if __name__=='__main__':
    main()
