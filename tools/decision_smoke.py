"""Run a fresh offline deployment using two contrasting examples, no dataset required."""
from tools.decision_predict import Predictor

def main():
    p=Predictor()
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    for text in (a,d):
        r=p(text,d)
        if text==a:
            assert r['meta']['backend']=='dual-1'
        assert all(0<=s['start']<=s['end']<len(text) and 0<=s['risk']<=1 for s in r['spans'])
        print(r['meta']['backend'],r['spans'],flush=True)
if __name__=='__main__':
    main()
