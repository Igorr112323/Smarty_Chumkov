"""Publicly reproducible Russian regression cases. Not a substitute for human evaluation."""
import hashlib
import json
from pathlib import Path
from tools.replay34 import dump, measure
from spanver.product import verify


def example(category,doc,answer,*marks):
    spans=[]
    for value in marks:
        left=answer.index(value,spans[-1]['end']+1 if spans else 0)
        spans.append(dict(start=left,end=left+len(value)-1,text=value))
    return dict(category=category,document_text=doc,model_output=answer,spans=spans)


def cases():
    places=['Казань','Томск','Калуга','Рязань','Самара','Сочи','Псков','Орёл','Тверь','Омск','Пермь','Уфа']
    for i in range(120):
        city=places[i%12]
        other=places[(i+5)%12]
        price=150+3*i
        tag=['🚊 ', '','Бюллетень. ',''][i%4]
        first=f'Пункт назначения рейса {700+i} — {city}.'
        second=f'Билет стоит {price} рублей.'
        full=tag+first+'\r\n'+second
        yield example('copy',full,full)
        yield example('omission',full,second)
        yield example('paraphrase',full,f'Стоимость билета на рейс {700+i} составляет {price} рублей.')
        changed=str(price+11)
        altered=second.replace(str(price),changed)
        yield example('number',full,tag+first+'\r\n'+altered,changed)
        wrong=first.replace(city,other)
        yield example('entity',full,wrong,other)
        yield example('two',full,tag+wrong+'\r\n'+altered,other,changed)
        sentence=f'Рейс {700+i} выполняется ежедневно.'
        yield example('negative',sentence,sentence.replace(' выполняется',' не выполняется'),'не')
        add='Гостям бесплатно предоставляют велосипеды.'
        yield example('addition',full,first+' '+add,add)
        yield example('bound-number',full+f' Льготный билет стоит {changed} рублей.',altered,changed)
        yield example('paraphrased-number',full,f'Стоимость билета на рейс {700+i} составляет {changed} рублей.',changed)


def main():
    rows=list(cases())
    assert len(rows)==1200
    raw=b''.join((json.dumps(r,ensure_ascii=False)+'\n').encode() for r in rows)
    Path('out/scenarios34.jsonl').write_bytes(raw)
    outputs=[verify(r['model_output'],r['document_text'])['spans'] for r in rows]
    result=dict(artificial=True,train=False,independent_acceptance=False,sha256=hashlib.sha256(raw).hexdigest(),
                total=measure(rows,outputs),groups={})
    for category in sorted(set(r['category'] for r in rows)):
        ids=[i for i,r in enumerate(rows) if r['category']==category]
        gold=[rows[i] for i in ids]
        pred=[outputs[i] for i in ids]
        exact=sum([(s['start'],s['end']) for s in r['spans']]==[(s['start'],s['end']) for s in p]
                  for r,p in zip(gold,pred))
        result['groups'][category]=dict(exact=exact,**measure(gold,pred))
        print(category,exact,len(ids))
    dump('scenarios.json',result)


if __name__=='__main__':
    main()
