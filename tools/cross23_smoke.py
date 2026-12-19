"""Run evidence overrides and the statistical path without using any training text."""
from tools.cross23_predict import Predictor
import sys
def main():
    d='В 2020 году мост длиной 720 метров открыт для пешеходов. У моста две опоры.'
    a='Мост открыли для пешеходов в 2020 году. Его высота составила 840 метров.'
    names=sys.argv[1:] or ['local/mixed-plain','focus/selected','place/selected','pool/safe']
    p=Predictor(names[0])
    assert not p(d,d)['spans']
    for key,answer,doc in [('missing',a,d),('supported',a,d+' Высота моста составила 840 метров.'),
         ('text','Мост был открыт для грузового транспорта. Его опоры сделаны из мрамора.',d)]:
        for name in names:
            p.select(name)
            reply=p(answer,doc)
            coords=[(s['start'],s['end']) for s in reply['spans']]
            print(key,name,coords,reply['meta'].get('measurement_rule'),flush=True)
            assert all(0<=l<=h<len(answer) for l,h in coords)
            if key=='missing':assert coords==[(40,71)] and reply['meta']['measurement_rule']
            if key=='supported':assert not reply['meta'].get('measurement_rule')
if __name__=='__main__':main()
