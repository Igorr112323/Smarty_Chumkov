"""One new, no-site Python process per distribution. No corpus or test fixtures."""
import math,sys,json,re,os,hashlib
from pathlib import Path
root=Path.cwd()
sys.path.insert(0,str(root))
from spanver import product as pr
assert Path(pr.__file__).resolve().parent==root/'spanver'
TAGS={'contradiction','number','temporal','entity','omission','scope','unsupported_addition'}
def fixed(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()

def pairs():
    a='Запись Ёж № 72 принята 25 апреля. Новый срок составил 2,6 недели.'
    u='Проба 🧪 '+a+'\n\tСледующий образец — 3,5 мг.\r\nКонец строки!'
    d='## 17\nВводная часть. '+u+' Далее продолжение.'
    long=''.join('Код %d занесён в каталог. '%i for i in range(61))
    return [
        (a,d),(u,d),('  '+a+'\n',d),(u.replace('2,6','3,6'),d),
        ('Срок\tсдвинули на год.\nСогласие нужно получить до среды.','Срок перенесли без указания новой даты.'),
        ('Вторник.','Понедельник.'),('×','z'),('Ё́ 😀\tи\t試験.','Идёт эксперимент.'),
        (long,long),(long.replace('54 ','30000 '),long),
        ('— '.join(str(k) for k in range(270)),'Цены приведены за неделю.'),
        ('Заявка подана.\n'+'К сведению: о дополнениях не сообщалось. '*4,'Полная заявка ещё не подана.')]
def inspect(a,d,r,method):
    x=r['meta']
    assert x['method']==method
    assert x['tokens']==len(a.split())
    assert x['answer_len']==len(a) and x['doc_len']==len(d)
    assert x['backend']=='compact'
    assert x['ai_share_validation_accepted'] and x['ai_share_calibrated']
    assert 0<=r['answer_risk']<=1 and 0<=r['ai_share']<=1 and 0<=x['reliability']<=1
    assert x['offsets']=='unicode-zero-based-inclusive'
    assert len(x['token_features'])==len(x['token_feature_means'])==5
    assert len(set(x['token_features']))==5
    assert all(math.isfinite(y) for y in x['token_feature_means'])
    assert x['n_spans']==len(r['spans'])
    prev=-1
    for s in r['spans']:
        assert prev<s['start']<=s['end']<len(a) and s['type'] in TAGS
        assert type(s['start']) is type(s['end']) is int
        assert 0<=s['risk']<=1 and 0<=s['confidence']<=1
        prev=s['end']
    return [(s['start'],s['end']) for s in r['spans']]
def mean(a,d,x):
    num=0
    values=[0.]*6
    for t,m in zip(pr.iter_tokens(a,d),re.finditer(r'\S+',a),strict=True):
        assert (t['start'],t['end'])==(m.start(),m.end()-1)
        f=t['features']
        assert len(f)==5 and all(math.isfinite(y) for y in f)
        assert 0<=t['risk']<=1
        for j,y in enumerate((*f,t['risk'])):values[j]+=y
        num+=1
    assert num==x['tokens'] and num
    target=[*x['token_feature_means'],x['mean_token_risk']]
    errors=[abs(s/num-t) for s,t in zip(values,target,strict=True)]
    assert max(errors)<1e-9,(num,errors,x['method'])
    return errors
def stable(r):
    r['meta'].pop('elapsed_ms',None)
    return r
def run(name):
    rows=features=hits=0
    full=hashlib.sha256()
    coord=hashlib.sha256()
    scores=hashlib.sha256()
    maxerr=[0.]*6
    for i,(a,d) in enumerate(pairs()):
        r=pr.verify(a,d,backend='compact')
        v=inspect(a,d,r,name)
        x=r['meta']
        delta=mean(a,d,x)
        maxerr=list(map(max,maxerr,delta))
        if i in (0,1,2,8):assert not v and x['path']=='literal'
        full.update(fixed(stable(r)))
        scores.update(fixed([r['answer_risk'],r['spans'],r['ai_share']]))
        coord.update(fixed(v))
        features+=x['tokens']
        hits+=len(v)
        rows+=1
    print(json.dumps(dict(version=sys.version.split()[0],name=name,inputs=rows,tokens=features,
        spans=hits,coord=coord.hexdigest(),pred=scores.hexdigest(),response=full.hexdigest(),errors=maxerr)))
if __name__=='__main__':run(sys.argv[1])
