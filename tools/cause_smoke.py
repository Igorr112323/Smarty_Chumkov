"""Fresh CPU verifier, without access to a training or evaluation file."""
from tools.cause_predict import Predictor

def main():
    infer=Predictor()
    source='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    claim='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    out=[]
    for a in [claim,source,source.replace('720','910'),claim]:
        r=infer(a,source)
        assert all(0<=s['start']<=s['end']<len(a) and 0<=s['risk']<=1 and 0<=s['confidence']<=1 for s in r['spans'])
        out.append(r['spans'])
        print(r['meta']['backend'],r['spans'],flush=True)
    assert out[0]==out[-1] and not out[1]
    assert len(out[2])==1 and source[out[2][0]['start']:out[2][0]['end']+1]=='720'
if __name__=='__main__':
    main()
