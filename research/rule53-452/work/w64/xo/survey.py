"""Non-mutating pre-experiment inventory of existing open C mistakes."""
from pathlib import Path
import re,sys,collections
D=Path(__file__).resolve().parent
W=D.parent
M=W/'xm'
sys.path[:0]=[str(D),str(W),str(M)]
from flow64 import *
from xmportable import xm64 as base
def normalize(x):
    return ' '.join(re.findall(r'\w+',x.casefold().replace('ё','е')))
def survey(g,results):
    digits=lambda text:re.findall(r'\d+(?:[.,]\d+)?',text.replace(',','.'))
    groups=collections.defaultdict(list)
    for i,r in enumerate(g):
        a=r['model_output'];d=base.clean_document(r['document_text'])
        raw=digits(a)
        body=re.sub(r'(?m)^[ \t]*\d{1,3}[.)](?=\s)','',a)
        regular=digits(body)
        doc=collections.Counter(digits(d))
        quotes=re.findall(r'["«“„]([^»"”\n]+)[»"”]',a)
        dims=bool(re.search(r'\d\s*(?:%|₽|тыс|млн|млрд|руб|км|кг|мин|час|метр|кв\b|см\b)',a,re.I))
        decline=bool(re.search(r'\b(?:не (?:содерж|упомин|указ|сообщ|объясн|говор|представ)|нет сведени|неизвест|нет информ|отсутству|недостаточ)',a,re.I))
        inside=any(normalize(q) and normalize(q) in normalize(d) for q in quotes)
        outside=any(normalize(q) and normalize(q) not in normalize(d) for q in quotes)
        missing=bool(set(regular)-set(doc))
        marker=a!=body
        year=bool(re.search(r'\b(?:1[0-9]{3}|20\d\d)\b',body))
        quantity=bool(set(normalize(a).split()) & set('один одно одной два дважды три четыре семь девять десять несколько половина треть больше ниже менее более превышает меньше'.split()))
        op=base.inspect64(d,a)
        expected=[(t['start'],t['end']) for t in r['spans']]
        wide=any(2*(h-l+1)>=len(a) for l,h in expected)
        code,mat=table(r)
        pred=results[i]
        pos=code(tuple(map(tuple,pred)))
        raw_counts=tuple(map(int,mat()[pos]))
        flags=dict(all=True,digits=bool(raw),digit_nolist=bool(regular),list=marker,list_only=marker and not regular,
                new_raw=bool(set(raw)-set(doc)),new_num=missing,known_num=bool(regular) and not missing,
                dim=dims,year=year,repeat=any(doc[x]>1 for x in regular),several=len(regular)>1,
                nolist_year=not marker and year,year_missing=year and missing,year_known=year and not missing,
                missing_not_year=missing and not year,quoted=bool(quotes),authentic=inside,unverified=outside,
                quote_has_digit=bool(quotes) and bool(regular),refusal=decline,colon=':' in a,
                bracket='(' in a,colon_list=':' in a and marker,quantity=quantity,verb_only=quantity and not raw,
                sem_clear=op[0]=='clear',sem_add=op[0]=='add',other=not regular and not quotes and not marker)
        for k,flag in flags.items():
            if flag:groups[k].append([1,wide,missing,op[0]=='add',op[0]=='clear',*raw_counts])
    return {key:list(map(int,np.sum(v,axis=0))) for key,v in groups.items()}
if __name__=='__main__':
    source=M/'local/coords.json'
    ref=read(M/'results.json')
    assert sha(source)==ref['local_coords']
    assert sha(M/'results.json')=='3821a3a97ed311544f17f00f9d0e5d3ac0eba77ef1d070c26c7973ae06a17239'
    inputs=dict(plan=sha(D/'survey.md'),code=sha(Path(__file__)),flow=sha(W/'flow64.py'),loader=sha(W/'data64.py'),
                predecessor=sha(M/'results.json'),predictions=sha(source))
    lock(D/'survey-start.json',dict(utc=now(),inputs=inputs,scope='train v7.C only'))
    g,*_=source_train()
    prior=read(source)['v7.C']['3127']
    out=survey(g,prior)
    assert out['all'][5:]==ref['metrics']['v7.C']['3127']['total']
    sha_out=write_json(D/'survey.json',dict(utc=now(),registered=sha(D/'survey-start.json'),fields=['n','wide','new_digits','add','clear','counts25'],audit=out))
    print('survey',sha_out)
    print('group n wide new add clear iou,tp,fp,fn token,tp,fp,fn,tn ans,tp,fp,fn,tn')
    for k,t in sorted(out.items()):
        print(k,*t[:5],t[13:16],t[17:21],t[21:25])
