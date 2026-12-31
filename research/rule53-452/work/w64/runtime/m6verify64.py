"""Only local invented cases and files from the signed P3/M6 engineering builds."""
from pathlib import Path
import ast,json,hashlib,re,sys,importlib.util
HOME=Path(__file__).resolve().parent
SOURCE='c50fe5190b03a58b32417b1be979919254aa9c8f6ade6435a8f843ec021fcc92'
def digest(data):return hashlib.sha256(data).hexdigest()
def previous():
    source=(HOME/'p3-artifacts/XP-2982/P3/standard/app/spanver/product.py').read_bytes()
    assert digest(source)==SOURCE
    def section(prefix):
        row,=[s for s in source.decode('utf8').split('\n') if s.startswith(prefix)]
        return ast.literal_eval(row[len(prefix):])
    direct=section('        table=')
    ground=section('    CONSTANTS=')
    return direct,ground
def attributes(p):
    return (p.pattern,p.flags,p.groups,dict(p.groupindex))
def found(p,text):
    return [(m.span(),m.groups(),m.groupdict(),m.lastindex,m.lastgroup,m.regs) for m in p.finditer(text)]
def check(product,base,audit):
    meta=json.loads((base.parent.parent/'standard/receipt.json').read_bytes())
    note=meta['asset']
    assert note['source']=='2a8581d888ef7d95c637ceb99f41015a44e9e6611ddd4eeac450dbddd1d7ca94' and note['original']==[35,43] and note['keys']==75
    src=base/'spanver/product.py'
    assert digest(src.read_bytes())==meta['product']
    assert digest((src.parent/'runtime64.z').read_bytes())==note['payload']
    assert digest(product._words64)==note['word_sha']
    built=Path(product.__cached__)
    assert built==Path(importlib.util.cache_from_source(str(src)))
    use=base.parent.name=='standard'
    assert built.exists()==use
    assert audit==([] if use else [str(src)]),audit
    if use:
        details=built.read_bytes()
        assert details[:4]==importlib.util.MAGIC_NUMBER and details[4:8]==b'\3\0\0\0'
        assert details[8:16]==importlib.util.source_hash(src.read_bytes())
    if sys.version_info[:2]==(3,12):
        positions=tuple(product._constants64.__code__.co_positions())
        assert all(line[2] is None and line[3] is None for line in positions)==use
    assert product._rt64_regex(('foreign',)) is re.compile
    assert product._rt64_compile is not re.compile
    assert attributes(product._rt64_compile('a?b'))==attributes(re.compile('a?b'))
    direct,ground=previous()
    assert len(direct)==35 and len(ground)==43
    rows=[(p,f,final,seq,g,dict(names),tuple(index)) for p,f,final,seq,g,names,index in direct]
    rows+=[(p,f,final,seq,g,dict(names),tuple(index)) for f,(p,final,seq,g,names,index) in ground]
    lookup={(product._L64[row[0]],row[1]):i for i,row in enumerate(product._keys64)}
    assert len(lookup)==len(product._keys64)==75 and len(product._binds64)==43
    samples=['',' ','\r\n  ## 2028\nАртём получил 7 ㎏ от ООО «Потомок».',
      '19.03.2024 — требовалось восемь и 24 велосипеда. 𝟘𝟙. № 17. ~5,45 м.',
      'Сводка! Склады №10 и 7. Афанасьев не увёз пломбы в мае. Но никто не обещал.',
      '\tустановила кран.\n  ## 7\r\nУслуга предоставлена 3,5 тыс. покупателей',
      'добавились ₀, индексы ٢ и ۲۰, смета 1 300 руб. КБ, ГОСТ, тел. 45.',
      '✓ 😀\nнедоступность изделия до 21:35 при замене заняла 2 часа и 3 минуты.']
    hits=0
    for i,(p,f,final,seq,g,names,index) in enumerate(rows):
        j=lookup[p,f]
        if i>=len(direct):assert product._binds64[i-len(direct)]==j
        slot,flags,final2,g2,names2,index2,start,n,m=product._keys64[j]
        assert (p,f,final,seq,g,names,index)==(product._L64[slot],flags,final2,
            bytes(product._words64[start:start+n]),g2,dict(names2),tuple(index2))
        restored=product._rt64_compile(p,f)
        normal=re.compile(p,f)
        assert attributes(restored)==attributes(normal)
        for t in samples:
            truth=found(normal,t)
            assert found(restored,t)==truth
            hits+=len(truth)
    assert hits>0
    return dict(runtime=len(direct),e2=len(ground),unique=len(lookup),comparisons=len(rows)*len(samples),
        hits=hits,checked_hash=use,opt_out_wrong_abi=True,compiled_source=audit!=[],payload=note['payload'])
def damaged():
    assert sys.flags.dont_write_bytecode and sys.flags.isolated and sys.flags.no_site
    root=Path.cwd().resolve()
    assert root.parent.name=='technical-26-m6' and root.name=='damage'
    sys.path.insert(0,str(root))
    import _sre,zlib,stat,math
    calls=[]
    old=zlib.decompress
    def caught(*args,**kw):
        calls.append('unexpected')
        raise AssertionError('Damaged compressed content reached decompression')
    zlib.decompress=caught
    try:
        try:from spanver import product
        except ValueError as error:
            assert str(error)=='Контрольная сумма модели не совпадает.' and not calls
            print(json.dumps(dict(exception='ValueError',rejected_before_inflate=True)))
        else:raise AssertionError('Changed resource accepted')
    finally:zlib.decompress=old
if __name__=='__main__':damaged()
