"""Apply the request-scoped compute cache without modifying trained paths or their parameters."""
from stage65 import *
from latency_audit import cache65
REV=Path(__file__).resolve()
CACHE=PACK/'cache'
SOURCEPIN='2c7be0a0d3cc83c74f851d720227e96feba2311d84514487944652e9a00b618b'
REGC='536831caa02d1213b394bfa326d06cc8c9d982a61a491280430670d94708171a'
def checkcache():
    assert sha(CACHE/'registration.json')==REGC
    reg=read(CACHE/'registration.json')
    assert sha(CACHE/'plan.md')==reg['plan']
    assert sha(SCRIPT)==reg['stage'] and sha(THIS)==PPIN==reg['source']
    assert sha(PACK/'technical/i1/complete.json')==reg['tech']
    assert sha(U/'latency_audit/cache65.py')==reg['cache']==SOURCEPIN
    assert sha(U/'clients/c652/run-lab-i1/incident.json')==reg['incident']
def request_scoped(files,meta):
    assert sha(Path(cache65.__file__))==SOURCEPIN
    source={k:files[k[4:]] for k in (cache65.EV,cache65.FT)}
    patched=cache65.apply(source)
    assert cache65.revert(patched)==source
    for key,data in patched.items():
        assert key in source and key.startswith('src/spanver/')
        files[key[4:]]=data
    assert H(files['spanver/feat65.py'])=='857816a394e1f6c46b8df9b479bbbddbfac8508d859dac277192fd9839e94489'
    path='spanver/product.py'
    text=files[path].decode()
    start=text.index('        spans = select(')
    end=text.index('\n    else:\n        raise ValueError',start)
    seg=text[start:end]
    seg=seg.replace('        from .feat65 import summary\n','')
    tmpl='        from .feat65 import alignment_scope,summary\n        with alignment_scope(answer,document):\n'
    text=text[:start]+tmpl+'\n'.join('    '+r for r in seg.splitlines())+text[end:]
    assert text.index('    start = time.perf_counter()')<text.index('with alignment_scope(')<text.index('spans = select(')<text.index('spans = transform(')<text.index('result = attach(')<text.index("update(summary(answer,document))")<text.index('elapsed_ms=')
    files[path]=text.encode()
    return files,dict(meta,route='index+request',runtime_cache=SOURCEPIN)
def build(tag):
    checkcache()
    assert re.fullmatch(r'i2[a-z0-9]*',tag)
    fixed=deps()
    out=CACHE/tag;out.mkdir()
    d,s=confirm_selection('width')
    assert s['fixed']==347 and sha(d/'choice.json')=='44f0e2b7317bc743d9e1701388f2628997d7f7bc2349e05812a921a14a0439c6'
    start=once(out/'start.json',dict(utc=now(),inputs=fixed,registration=REGC,source=sha(REV),prior=sha(SCRIPT),selection=sha(d/'choice.json'),
                mode='index+request',cpu='fold',scope='engineering',frozen_quality=True))
    try:
        info=two_copies(out,'width',347,'index',request_scoped)
        previous=read(PACK/'technical/i1/copy-1/members.json')
        members=read(out/'copy-1/members.json')
        assert previous.keys()==members.keys()
        delta=sorted(n for n in members if previous[n]!=members[n])
        assert delta==sorted(['SHA256SUMS.txt','spanver/product.py','spanver/feat65.py','spanver/evidence34.py'])
        assert deps()==fixed
        checkcache()
    except BaseException as err:
        import traceback
        once(out/'failure.json',dict(utc=now(),start=start,problem=type(err).__name__,frames=[(Path(x.filename).name,x.name,x.lineno)
                                   for x in traceback.extract_tb(err.__traceback__)]))
        raise
    print('Cached carrier',once(out/'complete.json',dict(utc=now(),begin=start,receipt=info,copies=2,same=True,changes=delta)))
if __name__=='__main__':build(*sys.argv[1:])
