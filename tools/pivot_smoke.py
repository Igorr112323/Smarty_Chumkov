"""Exercise packaged predictors on a factual addition, supported counterpart, and identity."""
import sys
from tools.pivot_predict import Predictor
def main():
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    names=sys.argv[1:] or ['retain/blend-precision-50','retain/local-fixed-phrase-0','blend/fact-strict']
    p=Predictor(names[0])
    assert p(d,d)['spans']==[]
    for label,doc in [('unsupported',d),('supported',d+' Высота моста составила 840 метров.')]:
        for name in names:
            p.variant=name
            detected=p(a,doc)
            regs=[(v['start'],v['end']) for v in detected['spans']]
            print(label,name,regs,detected['meta'].get('measurement_rule'),flush=True)
            assert all(0<=lo<=hi<len(a) for lo,hi in regs)
            if label=='supported':
                assert not detected['meta'].get('measurement_rule')
            if label=='unsupported' and (name=='blend/fact-strict' or name.startswith(('retain/','veto/'))):
                assert regs==[(40,71)] and a[40:72]=='Его высота составила 840 метров.'
if __name__=='__main__':main()
