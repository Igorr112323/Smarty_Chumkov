"""Create a single local audit view from checked aggregate tables. No external dependencies."""
from pathlib import Path
import hashlib,csv,io,json,sys,os,re
def raw(p):return p.read_bytes()
def sha(data):return hashlib.sha256(data).hexdigest()
def rows(p):return list(csv.DictReader(io.StringIO(raw(p).decode('utf-8-sig'))))
def number(v):
    if not v:return None
    assert v.isdecimal()
    return int(v)
def enc(v):
    return json.dumps(v,separators=(',',':'),sort_keys=True,ensure_ascii=False,allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def bundle(base):
    folder=base/'tables'
    files=['models','folds-wide','families']
    archive={n:sha(raw(folder/(n+'.csv'))) for n in files}
    models=rows(folder/'models.csv')
    records=rows(folder/'folds-wide.csv')
    groups=rows(folder/'families.csv')
    assert (len(models),len(records),len(groups))==(253,7384,39)
    refs=sorted(set(r['reference'] for r in records))
    assert len(refs)==295
    for n in refs:
        assert re.fullmatch(r'[a-zA-Z0-9._/-]+\.json',n) and '..' not in n and (base/'evidence'/n).is_file()
    names=['coverage','one','iou','tokens','answers','audit']
    fields=[name+'_'+k for name in names for k in ('TP','FP','FN','TN')]+['audit_outside']
    data={}
    for r in records:
        name=r['method']
        assert re.fullmatch('[a-zA-Z0-9+_.-]+',name)
        key=r['part'] if r['scheme']=='public' else r['scheme']+r['part']
        assert key in ('val','v7T','gkfT','v7C','gkfC')
        fold=r['fold']
        assert fold in ('micro','0','1','2','3','4')
        segment=data.setdefault(name,{}).setdefault(key,{})
        assert fold not in segment
        v=[number(r[i]) for i in fields]
        assert [j for j,x in enumerate(v) if x is None]==[3,7,11]
        scores=[]
        for i in (0,12,16):
            t,p,n=v[i:i+3]
            scores.append(2*t>=(p+n) and t>0)
        for i in (12,16,20):
            scores.append(5*v[i+1]<=2*(v[i+1]+v[i+3]))
        result=r['pass_D']=='True'
        assert all(scores)==result
        assert re.fullmatch('[A-Za-z0-9._+-]+',r['option'])
        segment[fold]=[int(r['pairs']),r['option'],refs.index(r['reference']),int(result),v]
    assert len(data)==299
    for name,segments in data.items():
        for key,s in segments.items():
            total=s['micro']
            if key=='val':assert len(s)==1 and total[0]==150
            else:
                assert len(s)==6 and total[0]==551
                for j in range(25):
                    assert sum(s[str(i)][4][j] or 0 for i in range(5))==(total[4][j] or 0)
    meta={r['method']:{k:r[k] for k in ('stage','policy','bytes','rank_S','zip_sha256','weights_sha256','config_sha256')} for r in models}
    for label,info in meta.items():
        assert set(data[label])=={'val','v7T','gkfT','v7C','gkfC'}
        assert all(re.fullmatch('[0-9a-f]{64}',info[k]) for k in ['zip_sha256','weights_sha256','config_sha256'])
    defs={r['family']:[r['title'],int(r['options']),int(r['retained'])] for r in groups}
    assert sum(a[1] for a in defs.values())==555153 and sum(a[2] for a in defs.values())==253
    return dict(data=data,meta=meta,files=archive,refs=refs,groups=defs,order=[m['method'] for m in models])
def render(base,templates=None):
    path=templates or base/'source/review'
    text=(path/'layout.html').read_text(encoding='utf8')
    for token,value in [('@@STYLE@@',(path/'visual.css').read_text(encoding='utf8')),
                   ('@@SCRIPT@@',(path/'logic.js').read_text(encoding='utf8')),
                   ('@@CONTENT@@',enc(bundle(base)))]:
        assert text.count(token)==1
        text=text.replace(token,value)
    assert '@@' not in text and 'https://' not in text and 'http://' not in text
    return text.encode()
if __name__=='__main__':
    root=Path(os.environ['WORK63'])/'publication/review'
    base=Path(os.environ['KIT63'])
    assert __debug__ and len(sys.argv)==2 and re.fullmatch('v[0-9]+',sys.argv[1])
    p=root/sys.argv[1]
    p.mkdir()
    encoded=render(base,root)
    with (p/'Review.html').open('xb') as f:f.write(encoded)
    print('Generated',len(encoded),sha(encoded))
