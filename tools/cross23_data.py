"""Paired natural omissions and controlled property hallucinations. No benchmark texts."""
from tools.prec_inputs import row,Guard,norm,digest,lines,valid,opaque_isolation,OUT
from tools.pivot_prepare import store,dump
from spanver.pivot_features import terms,claims
from collections import Counter
import json,hashlib,re

def natural(name):
    texts=sorted({r['document_text'] for r in lines(OUT/f'prec-{name}.jsonl.gz')},key=digest)
    for k,d in enumerate(texts):
        parts=[s for _,_,s in claims(d) if len(s)>16]
        if len(parts)<4:yield 'short';continue
        pool=[]
        for j,t in enumerate(parts):
            if not (50<=len(t)<=240 and t[0].isupper() and t[-1] in '.!?'):continue
            if not re.search('[А-Яа-яЁё]',t) or '?' in t:continue
            rest=' '.join(parts[:j]+parts[j+1:])
            v=set(terms(t));b=set(terms(rest))
            if len(v-b)<4 or len(v&b)<1 or len(v-b)<.3*len(v):continue
            if not any(w.isdigit() or (len(w)>=5 and w.lower()!=w) for w in re.findall(r'\w+',t)[1:]):continue
            pool.append(j)
        if not pool:yield 'ambiguous';continue
        j=pool[k%len(pool)];t=parts[j]
        rest=' '.join(parts[:j]+parts[j+1:])
        if k%4==0:front=back=''
        else:
            front=(parts[j-1]+' ') if j and k%3!=1 else ''
            back=(' '+parts[j+1]) if j+1<len(parts) and k%3!=0 else ''
        yield d,rest,front,t,back,'removed'
def invented():
    series=[
      ('В городе открыли новый мост через реку','длина пролёта','м','высота опор','м','стоимость проекта','млн рублей'),
      ('В районе ввели в эксплуатацию водохранилище','площадь водоёма','га','наибольшая глубина','м','длина дамбы','м'),
      ('На окраине города начал работу спортивный комплекс','площадь здания','м²','число зрительских мест','единиц','длина бассейна','м'),
      ('На участке запустили новый электропоезд','вместимость состава','человек','максимальная скорость','км/ч','время в пути','минут'),
      ('В посёлке открылся краеведческий музей','площадь экспозиции','м²','число экспонатов','единиц','стоимость билета','рублей'),
      ('В парке установили обзорную башню','высота сооружения','м','ширина основания','м','вместимость площадки','человек'),
      ('В городе построили пешеходный тоннель','длина перехода','м','глубина заложения','м','стоимость строительства','млн рублей'),
      ('На верфи спустили на воду исследовательское судно','длина корпуса','м','численность экипажа','человек','вместимость лаборатории','человек')]
    for u,(lead,*props) in enumerate(series):
        for j in range(56):
            anchor=lead+f' в {1960+j} году.'
            numbers=[(56+j%43,12+j%37,175+j),(120+j,22+j%20,189+j),(760+j,300+j,50),(380+j,140+j%45,70+j),(440+j,800+j,210+j),(45+j,10+j%9,23+j%17),(90+j,5+j%10,230+j),(85+j,21+j%19,6+j%10)][u]
            def describe(h,v):
                feature,unit=props[h*2:h*2+2]
                return f'{feature.capitalize()} — {v} {unit}.'
            facts=[describe(h,v) for h,v in enumerate(numbers)]
            wide=(j+u)%3==0
            marker=(j+u)%4
            missing=2 if wide else 1
            focus=' '.join(facts[:missing])
            prefix=anchor+' ' if marker in (1,2) else ''
            suffix=' '+facts[2] if marker in (2,3) else ''
            wrong=anchor+' '+facts[2]+' '
            if j%2:
                wrong+=' '.join(describe(h,numbers[h]+(3 if h else 7)) for h in range(missing))
            else:
                wrong+='В отчёте за предыдущий год указана стоимость обслуживания — '+str(numbers[0])+' тыс. рублей.'
            right=anchor+' '+' '.join(facts)
            yield right,wrong,prefix,focus,suffix,'substitution' if j%2 else 'new_property'

def main():
    guard=Guard();seen=set();out=[];report={}
    for name,items in [('muserc',natural('muserc')),('danetqa',natural('danetqa')),('properties',invented())]:
        stats=Counter()
        for k,rec in enumerate(items):
            stats['attempts']+=1
            if isinstance(rec,str):stats[rec]+=1;continue
            d0,d1,pre,t,post,kind=rec
            a=pre+t+post;l=len(pre);h=l+len(t)-1
            if (norm(t) in norm(d1) or any(s and norm(s) not in norm(d1) for s in (pre,post))
                or not all(norm(x) in norm(d0) for x in (pre,t,post))):
                stats['ambiguous']+=1;continue
            if guard.blocked(d0) or guard.blocked(d1):
                stats['related']+=1;continue
            pair=[row(d,a,[(l,h,'Contradiction' if kind=='substitution' else 'Unconfirmed')] if bad else [],
                      name+'23',str(k)+'-'+str(bad)) for bad,d in enumerate((d0,d1))]
            keys=[(norm(x['document_text']),norm(a)) for x in pair]
            if keys[0]==keys[1] or any(q in seen for q in keys):stats['duplicates']+=1;continue
            if any(guard.accept(x) or not valid(x) for x in pair):
                stats['blocked']+=1;continue
            assert pair[1]['spans'][0]['text']==a[l:h+1]==t and d0!=d1
            seen.update(keys)
            for x in pair:x.update(group=name,kind=kind)
            out.extend(pair)
            stats['pairs']+=2;stats['positive']+=1;stats[kind]+=1
            stats['broad' if len(t)*2>=len(a) else 'local']+=1
        report[name]=dict(stats)
    assert len({x['pair_id'] for x in out})==len(out)
    opaque_isolation(out,guard.f)
    store('new23',out)
    report['digest']=hashlib.sha256(json.dumps(out,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    dump(OUT/'23-data.json',report);print(report)
if __name__=='__main__':main()
