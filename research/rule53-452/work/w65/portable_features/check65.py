"""Check the unmodified align on synthetic Unicode. No application invocation."""
import hashlib, json, math, random, re, struct, sys, zlib
from pathlib import Path
ROOT = Path(__file__).resolve().parent
SOURCE = ROOT.parent/'portable/base02/copy-1'
PLAN = 'c807d0287b9e9a940cbf0457745258cecf9695240d2de4491e7c41b871e40386'
INVENTORY = '3e4fde5b9e48cf9b6541c4c398ff9f665e6d70c92beedfe40747905b450acfa3'
FEATURE = '6871cc61839818c499795aee3972aa69b3a875c14e63f48868a7db642b966604'
MODULES = ('__init__','compact_claims','claim_inference','support_windows',
           'protocol_candidates','module','locate','types','answer_risk')
SEED = 650055
LIMIT = 2_000_000
SCHEMA = 'compact-align65-whitespace-v1'

def sign(b):
    return hashlib.sha256(b).hexdigest()

def encode(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def save(p,raw):
    assert ROOT in p.parents and p.resolve()==p
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:
        f.write(raw)
    assert p.read_bytes()==raw
    return sign(raw)

def bound(path,expected):
    assert path.resolve()==path and not path.is_symlink()
    data=path.read_bytes()
    if sign(data)!=expected:
        raise ValueError('Source changed')
    return data

def guard(op,args):
    if op in ('subprocess.Popen','socket.connect','socket.bind','os.system'):
        raise RuntimeError('No external execution')
    if op=='import':
        name=args[0]
        if name.startswith('spanver.') and name.split('.')[1] not in (*MODULES,'feat65'):
            raise RuntimeError('Application import blocked')
        if name.split('.')[0] in ('numpy','torch','transformers','scipy'):
            raise RuntimeError('Heavy import blocked')

def isolated(out):
    bound(ROOT/'plan.md', PLAN)
    signatures=json.loads(bound(SOURCE/'directory.json',INVENTORY))
    base=out/'src'
    for module in MODULES:
        key='spanver/'+module+'.py'
        save(base/key,bound(SOURCE/'src'/key,signatures[key]))
    save(base/'spanver/feat65.py',bound(ROOT/'feat65.py',FEATURE))
    sys.path.insert(0,str(base))
    from spanver import compact_claims, feat65
    assert Path(feat65.__file__).resolve()==base/'spanver/feat65.py'
    assert Path(compact_claims.__file__).resolve()==base/'spanver/compact_claims.py'
    assert feat65.SCHEMA==SCHEMA
    return compact_claims.align,feat65

def small():
    yield '', ''
    yield '\r\n\t  \u00a0\u2009\u2028', 'Белый лёд.'
    yield 'Чемодан', ''
    yield 'Ёж ушёл', 'Ёж ушёл'
    yield 'ЁЖ ... ушёл', 'ёж ушёл'
    yield 'Чай чай ЧАЙ чай', 'Чай. чай.'
    yield '123-45:67,8/90.23 №42', '123 45 67,8 90.23 42'
    yield '## Сводка\nсиняя ива', '## Сводка\nсиняя ива'
    yield 'Зима дом весна', '## Зима\r\nдом\n## Весна'
    yield 'Ёж 🌟🌟 🌠 🪐 !! 🐈', '## заголовок\nёж 🌠'
    yield 'восход/закат!река??', 'ЗАКАТ восход река'
    yield 'азбука!дорога...дерево', 'азбука дорога дерево'
    yield 'İskra ıſKK 🚀İ!!', '## İskra ıſKK\nİskra ıſKK'
    yield 'Фе\u0308дор и ЁЛКА', 'Фёдор и еЛка'
    yield '\u202fдом\n#\tрека/лес!', 'дом река лес'
    yield '١٢٫٧ Kété µ Ⅷ३２.５', '١٢ ٧ Ⅷ३２.５'
    yield 'हिन्दी 中文 树 ⚗️', '模型 ⚗️'
    yield 'АБВ\u200dГДЕ_жo-зи+++к', 'АБВ ГДЕ жо зи к'
    yield 'Дождь 2а4\nМоре 7,2.1', '## Заголовок\nМоре дождь 2 а 4 7,2 1'
    yield 'Синий ручей синим ручьём', 'Синяя синька ручьями ручей'
    yield 'Янтарная. минута: ларь!', 'Янтарный ящик.'
    yield 'метки!', 'метки!'
    yield '...\n... # ## ~~~ + — ♞   ','## Глава\n### Иное жук'
    yield 'сто 1 один 2 два 3', '1 один два 2 сто 3'
    yield 'Три\u001cчетыре\u0085пять\u001e6\u001f', 'Три\nчетыре пять 6'
    yield '\ufeffяблоко\u200bморковь', '\ufeffяблоко\u200bморковь'
    for size in (1,2,255,256,257,511,512,513,9001):
        yield ' '.join('медведь' if j%2 else 'Клён' for j in range(size)), 'Клён липа'
        yield '/'.join('медведь' if j%2 else 'Клён' for j in range(size)), 'Медведь клён'
    yield '/'.join(str(i) for i in range(12_000)), ' '.join(str(i) for i in range(12_100))

def random_texts():
    rng=random.Random(SEED)
    items=('лес','РЫБКА','заметили','весна','лиса','вчера','Река','сосулька','Промежуток',
           'медведем','берёзка','позже','лимон','МОРЕ','Один','зонт','мел','Ёжик','їжак','J',
           '...', '#','--','🧭','🐈','☁️','♫','ॠ','伊','Ｂ','𝔹','K','İ','ı','ſ','ß','e\u0301',
           'Ёж-медведь','1.250','۰۲۱','№1/2','23,7','{{}}','18','А/Б','Я2Л7','7','0750','A.B.C')
    sep=(' ','  ','\t','\r\n', '\n','\u200a','\u00a0','\u2028','\u2029','\u200b','\u200d','/','-','+','.?','')
    def chunk():
        return ''.join(rng.choice(items)+rng.choice(sep) for _ in range(rng.randrange(0,19)))
    for j in range(768):
        p,q=chunk(),chunk()
        header=rng.choice(['', '## Синяя секция\r\n','##\tШторм!!!\n','# текст\n','##День\n','## Заголовок'])
        document=header+p+'\n'+header+q
        answer=(p if j%3==0 else q if j%3==1 else chunk())+rng.choice(sep)+chunk()
        yield answer,document

def stretch(s):
    return (s*(1+LIMIT//len(s)))[:LIMIT]

def large():
    yield 'Я'*LIMIT,'Я'*LIMIT
    yield '🧭'*LIMIT,'🎨'*LIMIT
    yield stretch('Рассвет-стекло/улица! 123,0 💡!  '),stretch('## Северная сторона\nСтекло улица 123,0 рассвет. ')
    yield stretch('Караван/берег-камень.'),stretch('## Важный заголовок\nБерег.Караван камень. ')
    yield stretch('!!! '),stretch('Зеркало. Скрипка. Тетрадь. ')

def nonspace(text):
    i=0
    while i<len(text):
        while i<len(text) and text[i].isspace():
            i+=1
        if i==len(text):
            break
        j=i
        while i<len(text) and not text[i].isspace():
            i+=1
        yield j,i-1

def exact(a,b):
    if type(a) is not type(b):
        return False
    if type(a) is float:
        return a.hex()==b.hex()
    if type(a) is tuple:
        return len(a)==len(b) and all(exact(x,y) for x,y in zip(a,b))
    return a==b

def mean(rows):
    if not rows:
        return (0.,)*5
    return tuple(math.fsum(row[i] for row in rows)/len(rows) for i in range(5))

def verify(align,subject):
    state=hashlib.sha256()
    pack_word=struct.Struct('<i3diii??').pack
    pack_token=struct.Struct('<ii5d').pack
    counts=dict(cases=0,small=0,random=0,large=0,words=0,values=0,tokens=0,
                single=0,multi=0,nonlexical=0,empty=0,summaries=0,headers=0)
    peaks=dict(max_answer=0,max_document=0,max_token=0,max_words=0,max_tokens=0,max_ulp=0.0)
    def close(x,y):
        assert len(x)==len(y)==5
        for folded,direct in zip(x,y):
            assert math.isfinite(folded)
            dist=abs(folded-direct)/math.ulp(direct)
            peaks['max_ulp']=max(peaks['max_ulp'],dist)
            assert dist<=4
    def trial(a,d):
        n,original=align(a,d)
        assert n==subject._Document(d).size
        counts['cases']+=1
        counts['headers']+=int('##' in d)
        peaks['max_document']=max(peaks['max_document'],len(d))
        peaks['max_answer']=max(peaks['max_answer'],len(a))
        peaks['max_words']=max(peaks['max_words'],len(original))
        for (offset,vector,length,number,upper),row in zip(original,subject.iter_words(a,d),strict=True):
            assert exact((offset,vector,length,number,upper),row)
            assert all(map(math.isfinite,vector))
            state.update(pack_word(offset,*vector,length,number,upper))
            counts['words']+=1
            counts['values']+=5
        # Independent grouping by Unicode whitespace. Coordinates never use
        # the length of a casefolded string.
        q=math.exp(6)
        absent=(math.log(n+q)-6*q/(n+q),1-q/(n+q),0.,1,0)
        tokens=[]
        pos=0
        for (l,r),(left,right,f) in zip(nonspace(a),subject.iter_tokens(a,d),strict=True):
            assert type(left) is int and type(right) is int
            assert (l,r)==(left,right) and 0<=l<=r<len(a)
            assert type(f) is tuple and len(f)==5 and all(map(math.isfinite,f))
            first=pos
            while pos<len(original) and original[pos][0]<=r:
                assert l<=original[pos][0]<=r
                pos+=1
            if pos==first:
                assert exact(f,absent)
                counts['nonlexical']+=1
            elif pos==first+1:
                assert exact(f,original[first][1])
                counts['single']+=1
            else:
                full=mean([original[i][1] for i in range(first,pos)])
                close(f,full)
                counts['multi']+=1
            tokens.append(f)
            counts['tokens']+=1
            peaks['max_token']=max(peaks['max_token'],r-l+1)
            state.update(pack_token(l,r,*f))
        assert pos==len(original)
        peaks['max_tokens']=max(peaks['max_tokens'],len(tokens))
        assert len(tokens)==sum(1 for _ in re.finditer(r'\S+',a))
        result=subject.summary(a,d)
        assert list(result)==['tokens','token_feature_means','token_feature_schema']
        assert type(result['tokens']) is int and result['tokens']==len(tokens)
        assert type(result['token_feature_means']) is list
        assert result['token_feature_schema']==SCHEMA
        close(result['token_feature_means'],mean(tokens))
        counts['summaries']+=1
        counts['empty']+=int(not tokens)
        state.update(encode(result))
    for seq,items in [('small',small()),('random',random_texts()),('large',large())]:
        for a,d in items:
            trial(a,d)
            counts[seq]+=1
    assert counts['large']==5 and counts['random']==768 and all(counts.values())
    assert peaks['max_answer']==peaks['max_document']==peaks['max_token']==LIMIT
    assert counts['words']*5==counts['values']
    assert counts['tokens']==counts['nonlexical']+counts['single']+counts['multi']
    # Punctuation does not reset or replace the preceding lexical word.
    doc='липа рябина'
    rows=list(subject.iter_tokens('липа !!! рябина',doc))
    assert len(rows)==3 and rows[1][2][-1]==0 and rows[2][2][-1]==1
    one=subject.summary('липа/рябина 🐈',doc)
    two=subject.summary('липа/рябина 🐈','иной источник')
    assert one!=two and subject.summary('липа/рябина 🐈',doc)==one
    return counts,peaks,state.hexdigest()

def main(label):
    if not (__debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode and sys.flags.no_site):
        raise RuntimeError('Isolated unoptimized interpreter required')
    assert ROOT==Path('F:/Smarty_Chumkov_work/work/w65/portable_features')
    assert sys.version.split()[0] in ('3.10.11','3.12.14')
    assert re.fullmatch('[a-z][a-z0-9-]{0,32}',label)
    out=ROOT/label
    assert out.resolve()==out
    out.mkdir()
    try:
        sys.addaudithook(guard)
        original,subject=isolated(out)
        counts,peaks,proof=verify(original,subject)
        compress=zlib.compressobj(9,wbits=-15)
        plain=(ROOT/'feat65.py').read_bytes()
        info=dict(schema='token-audit.1', token_feature_schema=SCHEMA, input=INVENTORY, plan=PLAN, module=FEATURE,
                  checker=sign(Path(__file__).read_bytes()), python=sys.version.split()[0], seed=SEED,
                  counts=counts, maxima=peaks, word_parity=True, aligned_terms=True,
                  token_parity=True, correct_order=True, changed_application=False, timed=False,
                  payload=len(plain),deflate=len(compress.compress(plain)+compress.flush()),digest=proof)
        print('Synthetic token evidence',save(out/'complete.json',encode(info)),counts,peaks)
    except Exception as issue:
        save(out/'failure.json',encode({'error':type(issue).__name__}))
        raise

if __name__=='__main__':
    main(*sys.argv[1:])
