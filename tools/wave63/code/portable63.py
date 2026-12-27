"""Local offline integrity and synthetic API regression. For an already trusted ZIP only."""
from pathlib import Path
import hashlib,importlib.util,math,json,sys,os,random,re,tempfile,zipfile,zlib,struct,stat,shutil,contextlib
WEB='8d7047fcecc16031d78cb6dfb12e517ed0390e9c8ca1bd9dc75a685a037ca1a2'
TAGS={'contradiction','number','temporal','entity','omission','scope','unsupported_addition'}
CAL='865679b355195426643a8158e924076a28a68992e9b8acc2851b14e43b73d9e9'
VARS=('attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass')
def sha(data):return hashlib.sha256(data).hexdigest()
def raw(obj):return json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def failclosed(event,args):
    if event.startswith('socket.') or event in ('os.system','subprocess.Popen','os.spawn','webbrowser.open'):
        raise PermissionError('offline, single-process unit test')
def checkzip(p,expected,dst):
    assert sha(p.read_bytes())==expected
    original={}
    with zipfile.ZipFile(p) as z:
        assert not z.testzip()
        for info in z.infolist():
            n=info.filename
            assert dst in (dst/n).resolve().parents and not n.startswith('/') and '\\' not in n and ':' not in n
            assert not stat.S_ISLNK(info.external_attr>>16) and n not in original and not (dst/n).exists()
            assert n.startswith('spanver/') or n in ('README.txt','SHA256SUMS.txt')
            assert not n.endswith(('.exe','.dll','.pyd','.jsonl','.tsv','.csv','.pdf'))
            original[n]=sha(z.read(n))
            z.extract(n,dst)
    assert len(set(n.lower() for n in original))==len(original)
    manifest={k:v for v,k in (q.split('  ',1) for q in (dst/'SHA256SUMS.txt').read_text('ascii').splitlines())}
    assert manifest=={k:v for k,v in original.items() if k!='SHA256SUMS.txt'}
    assert original['spanver/web.py']==WEB and original['spanver/share_calibration.json']==CAL
    if sys.version_info[:3]==(3,10,11):
        for path in dst.rglob('*.pyc'):
            pyc=path.read_bytes()
            src=Path(importlib.util.source_from_cache(str(path)))
            assert pyc[:4]==importlib.util.MAGIC_NUMBER and pyc[4:8]==b'\x03\0\0\0'
            assert importlib.util.source_hash(src.read_bytes())==pyc[8:16]
    return original
def corpus():
    # A bounded inventory of independent generated examples without annotated cases.
    a='Краткая сводка 🛰️ № 14.\r\nВ партии 5 изделий. Их отправили в Тулу.'
    d='Краткая сводка 🛰️ № 14.\r\nВ партии 7 изделий. Поставки в Тулу отменены.'
    yield a,a
    yield a,d
    for token in ['³','²','₆','⑵','⁰','١٠','３','0,05','½','Ⅻ','1' * 135,'−12','20.04.2025','\u0308','x\x85y','\U0001F9EA']:
        yield 'Записано '+token+' кг сырья.','Фиксировали 17 г сырья.'
    for size in (1,2,5,63,96,97,127,255,256,257,511,512,513,723):
        s=' '.join(('фраза' if k%11 else str(k)) for k in range(size))
        yield s,s
        yield s,d
    rng=random.Random(8271)
    for i in range(91):
        words=('часов','не','млн','рабочая','Москва','ё','й','🏭','включили','протокол','Итог','показатель',
               '.','.;','\t','\r\n','—','№','5%','кВт','4²','кг','2001','Вчера','\u00a0','Е\u0308','«первый»')
        def sentence():return '№ '+''.join(rng.choice(words)+rng.choice((' ',' ','','\t','\n')) for _ in range(5+i*3))
        a=sentence()
        yield a,('Пролог\n'+a+' Вывод.' if i%3==0 else sentence())
def rejects(fn,exc):
    try:fn()
    except exc:return
    raise AssertionError('expected '+exc.__name__)
def run(p,expected,area):
    assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and sys.version_info>=(3,10)
    assert __debug__ and not any(m=='spanver' or m.startswith('spanver.') for m in sys.modules)
    area.mkdir(exist_ok=True,parents=True)
    temp=Path(tempfile.mkdtemp(dir=area,prefix='offline-')).resolve()
    folder=temp/'unpacked'
    folder.mkdir()
    original=checkzip(p,expected,folder)
    sys.addaudithook(failclosed)
    sys.path.insert(0,str(folder))
    from spanver import product as pr,__version__
    assert __version__=='0.4.0' and Path(pr.__file__).resolve().parent==folder/'spanver'
    payload=(folder/'spanver/compact63.dat').read_bytes()
    assert sha(payload)==pr.MODEL_SHA
    numeric=json.loads(zlib.decompress(payload))
    name=numeric['name']
    assert name==pr.NAME
    num_cases=total=predictions=0
    full=hashlib.sha256()
    coord=hashlib.sha256()
    token_details=hashlib.sha256()
    direct=0
    pairs=list(corpus())
    for a,d in pairs:
        num_cases+=1
        result=pr.verify(a,d)
        meta=result['meta']
        assert meta['method']==name and meta['backend']=='compact' and len(result['spans'])==meta['n_spans']
        assert meta['answer_len']==len(a) and meta['doc_len']==len(d) and meta['tokens']==len(a.split())
        assert meta['offsets']=='unicode-zero-based-inclusive' and tuple(meta['token_features'])==VARS
        assert meta['ai_authorship_verified'] is False and meta['ai_share_validation_accepted'] and meta['ai_share_calibrated']
        assert meta['confidence_calibrated'] is False and meta['score_is_probability'] is False
        assert 0<=result['answer_risk']<=1 and 0<=result['ai_share']<=1
        assert meta['reliability']==round(1-result['answer_risk'],6)
        assert result['answer_risk']==round(max((z['risk'] for z in result['spans']),default=0.),4)
        if a==d:
            assert result['spans']==[] and result['ai_share']==0
            direct+=1
        last=-1
        for z in result['spans']:
            l,h=z['start'],z['end']
            assert type(l)==type(h)==int and last<l<=h<len(a) and a[l:h+1]
            assert z['type'] in TAGS and 0<=z['risk']<=1 and 0<=z['confidence']<=1
            last=h
            predictions+=1
        means=[0.]*6
        for case,m in zip(pr.iter_tokens(a,d),re.finditer(r'\S+',a),strict=True):
            assert (case['start'],case['end'])==(m.start(),m.end()-1)
            h,b,c,s,r=case['features']
            assert all(math.isfinite(x) and -1.e-11<=x<=1.+1.e-11 for x in (h,b,c,r))
            assert math.isfinite(s) and s>=-1.e-11
            risk=max(0.,min(1.,.14*h+.06*(1.-b)+.28*(1.-c)+.25*min(1.,s/14.)+.27*(1.-r)))
            assert abs(case['risk']-risk)<1.e-14
            for j,y in enumerate((h,b,c,s,r,case['risk'])):means[j]+=y
            total+=1
            token_details.update(raw(case))
        y=[v/meta['tokens'] for v in means]
        measured=[*meta['token_feature_means'],meta['mean_token_risk']]
        assert all(abs(u-v)<1.e-9 for u,v in zip(y,measured,strict=True))
        meta.pop('elapsed_ms')
        again=pr.verify(a,d,backend='compact',question='Вопрос не участвует.')
        again['meta'].pop('elapsed_ms')
        assert raw(result)==raw(again)
        coord.update(raw([(v['start'],v['end']) for v in result['spans']]))
        full.update(raw(result))
    bad=0
    for value in ('',None,' \t\n',0,[],b'X','\x00','\ud800','\udfff','x\0y','Ж'*2_000_001):
        exc=OverflowError if isinstance(value,str) and len(value)>2000000 else ValueError
        for p1,p2 in [(value,'Итог.'),('Итог.',value)]:
            rejects(lambda:pr.verify(p1,p2),exc)
            bad+=1
    rejects(lambda:pr.verify('Да','Да',backend='missing'),ValueError)
    for n,h in original.items():assert sha((folder/n).read_bytes())==h
    # Only newly created, separate copies are ever damaged here.
    checked=0
    for f,attribute,field in [('compact63.dat',pr,'_MODEL'),('share_calibration.json',pr,'_CFILE')]:
        copy=temp/f
        data=(folder/'spanver'/f).read_bytes()
        with copy.open('xb') as h:h.write(data+b'\0')
        assert copy.parent==temp
        source=getattr(attribute,field)
        try:
            setattr(attribute,field,copy)
            rejects(lambda:pr.verify('Проверка','Проверка'),ValueError)
            checked+=1
        finally:setattr(attribute,field,source)
        assert sha(source.read_bytes())==original['spanver/'+f]
    assert not any(t in sys.modules for t in ('torch','sklearn','numpy','transformers'))
    return dict(protocol_version='1.0.0',version=__version__,python=sys.version.split()[0],zip=expected,name=name,
        model=pr.MODEL_SHA,calibration=CAL,web=WEB,synthetic_pairs=num_cases,calls=num_cases*2,tokens=total,
        direct=direct,spans=predictions,invalid_inputs=bad+1,integrity_negative_tests=checked,
        full=full.hexdigest(),coord=coord.hexdigest(),features=token_details.hexdigest(),no_site=True,
        no_network=True,launcher=sha(Path(__file__).read_bytes()),files=len(original))
if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4:raise SystemExit('python -I -B -S -X utf8 portable63.py TRUSTED_ZIP SHA256 SCRATCH')
    print(json.dumps(run(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])),sort_keys=True,allow_nan=False))
