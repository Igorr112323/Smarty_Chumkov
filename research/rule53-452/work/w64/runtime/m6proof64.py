"""Additional, isolated, invented stress examples for the one-block reordering."""
from pathlib import Path
import sys,hashlib,json,collections,re
def packed(t):
    return json.dumps(t,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf8')
def digest(t):return hashlib.sha256(t).hexdigest()
def inputs():
    cases=[]
    sep=(' ','\r\n','\t','\u00a0','\x1c','\u2003','\u2028','\u3000')
    values=('станок','№4',':','🙂','7,8','в','2020','𝟚','и','т\u200bо')
    sizes=(1,2,95,96,97,255,256,257,511,512,513)
    for i,n in enumerate(sizes):
        for salt in (0,1):
            a=''.join( (sep[(i+j)%len(sep)] if j and salt else ' ' if j else '')+values[j%len(values)] for j in range(n))
            d='Участок проверен 16 августа. Станок №3 опечатан.'
            assert len(a)<=4096 and len(a.split())==len(re.findall('\\S+',a))==n
            cases.append((a,d))
    for prefix in ('','## 9\n','## E-21\n','## E-01\n  ## 8\r\n',' ## 𝟛\n## 7\n'):
        for a,d in (
            ('На склад привезли 15 ящиков. На складе оставили квитанцию.',
             'На склад привезли 25 ящиков. На складе оставили квитанцию.'),
            ('Бригада проверяла шкафы.','Бригада проверяла шкафы. Установили шесть замков.'),
            ('Техник починил 9 ламп. Соседи читали книгу.',
             'Техник починил 8 ламп. Согласование продолжилось в субботу.'),
            ('В январе выпущены 27 планшетов. В феврале выпущены 19 планшетов.',
             'В январе выпущены 52 планшета. В феврале выпущены 41 планшет.'),
            ('Поверхность защищена 𝟠 слоями. Поверхность защищена 𝟡 слоями.',
             'Поверхность защищена 𝟟 слоями. Поверхность защищена 𝟚 слоями.'),
            ('Счётчик проверили трижды. Техник сменил 4 элемента. Счётчик проверили трижды.',
             'Счётчик проверили трижды. Техник сменил 7 элементов.')):
            cases.append((a,prefix+d))
    for salt in (0,1):
        a=''.join('Лаборатория измерила %d деталей. Прибор оставили в ящике %d. '%(110+i,12+i) for i in range(16))
        d=''.join('Лаборатория измерила %d деталей. Прибор оставили в ящике %d. '%(810+i,12+i) for i in range(16))
        cases.append((a,d if salt else a))
    return cases,sizes
def forbid(*args,**kw):raise AssertionError('unexpected model access')
def run():
    root=Path.cwd().resolve()
    assert root.name=='app' and root.parent.name in ('standard','portable')
    assert sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.isolated and __debug__
    mode=root.parent.parent.name
    assert mode in ('U0','M6')
    old=mode=='U0'
    sys.path.insert(0,str(root))
    def block(event,args):
        if event.startswith('socket.') and event!='socket.__new__':raise AssertionError('No network')
    sys.addaudithook(block)
    from spanver import product as p
    cfg=p._resources()
    if old:
        assert digest((root/'spanver/product.py').read_bytes())=='c9284cafffb0ec80566b6322ed3c4acaff780ba14c20766d109121492ad47b1e'
    else:
        assert digest((root/'spanver/runtime64.z').read_bytes())==json.loads((root.parent.parent/'standard/receipt.json').read_bytes())['asset']['payload']
    artificial=[-.13,.12,-.18,.21,-.17,.2,.11,-.24,.07,.18]
    assert artificial!=cfg['theta']
    fold={k:v for k,v in cfg.items() if not k.startswith('_')}
    fold.update(name='TECH-ROLL',theta=artificial,model=dict(cfg['model'],theta=artificial))
    seen=collections.Counter()
    signals=collections.Counter()
    rows=[]
    if not old:
        actual=p._linked_plugin64()
        entry,statements,_=actual._bindings64()
        base=entry._lib_ground
        for name in ('_DEC','_PUN','_STOP','_HDR','_TOK','_norm','stem','channels','_next_counts'):
            assert getattr(base,name) is getattr(p,name),name
        start=entry._lib_lean.prepare
        resolve=statements.resolve64
        checked=p._checked_rows64
        def prepare(*a,**kw):
            seen['prepare']+=1
            return start(*a,**kw)
        def resolve_before(*a,**kw):
            assert not seen['prepare']
            decision,details=resolve(*a,**kw)
            seen['fallback' if decision is None else 'nonempty' if decision else 'empty']+=1
            return decision,details
        def gather(*a):
            active=p._request64.get()
            result=tuple(checked(*a))
            rows.extend(result)
            if active[3] is not None:
                assert all(x is y for x,y in zip(result,active[3],strict=True))
                seen['cached']+=1
            return result
        entry._lib_lean.prepare=prepare
        statements.resolve64=resolve_before
        p._checked_rows64=gather
    cases,sizes=inputs()
    out=hashlib.sha256()
    tokens=0
    selected=set()
    for a,d in cases:
        n=len(a.split())
        assert n==len(p._TOK.findall(a)) and min(n,257)==len(a.split(None,256))
        selected.add(n)
        assert p._request64.get() is None
        for iteration in (0,1):
            seen.clear()
            rows.clear()
            oldload=p._resources
            if iteration:p._resources=forbid
            try:
                if iteration:result=p.verify_fold(a,d,fold)
                else:
                    result=p.verify(a,d)
                    del result['meta']['elapsed_ms']
                vectors=p.token_rows64(a,d,(fold if iteration else cfg)['theta'])
            finally:p._resources=oldload
            assert p._request64.get() is None
            assert result['meta']['tokens']==len(vectors)==n
            if not old:
                assert entry._seg_request.get() is None
                assert tuple(rows)==vectors
                assert seen['prepare'] in (0,1)
                if seen['nonempty'] or seen['empty']:assert not seen['prepare'] and seen['cached'] and n<=256
                if seen['fallback']:assert seen['prepare']==1 and n<=256
                if n>256 and seen['prepare']:seen['multi']+=1
                if not seen['prepare']:assert seen['cached']
                signals.update(seen)
            tokens+=n
            out.update(packed([result,vectors]))
    assert set(sizes)<=selected
    if not old:
        assert min(signals[k] for k in ('prepare','cached','fallback','multi','nonempty'))>0,signals
        nan=(float('nan'),0.,0.,0.,0.)
        tok=p._request64.set(['a','a',tuple(artificial),((0,0,nan,0.),)])
        try:
            try:tuple(checked('a',(nan,)))
            except ValueError:pass
            else:raise AssertionError('non-finite cached channel accepted')
            try:p.token_rows64('a','a',cfg['theta'])
            except ValueError:pass
            else:raise AssertionError('different theta accepted')
        finally:p._request64.reset(tok)
        assert p._request64.get() is None
    return dict(mode=mode,checks=dict(signals),answer_and_tokens=out.hexdigest(),examples=digest(packed(cases)),
        sizes=list(sizes),cases=len(cases),calls=2*len(cases),tokens=tokens,signals=tokens*5)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,ensure_ascii=False))
