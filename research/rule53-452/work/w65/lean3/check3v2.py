"""L3.1 V2 synthetic parity. Sequential isolated filesystem imports, no timing."""
from pathlib import Path
import inspect,math,re,sys
sys.path.insert(0,str(Path.cwd()))
import guard3 as g
for path,digest in {
 'prepare3v2.py':'b7c21a97854a9a49fce44f25679a97da9e5bb49e452bd73c6bc1b7d3f0ca5af9',
 'cases3.py':'6282eacfd78762d1d93f6522e615acac3149f2f4a413b8d220ffdc41f90a5a83',
 'guard3.py':'3d5db7c2bd2b4bf9feeca60315022930bef61de8d5a0c8d155bcfde1b5c380ec'}.items():
    g.trusted(g.HERE/path,digest)
import prepare3v2 as prep
from prepare3v2 import files,out,proof,stage
from cases3 import PAIRS
ROOT=g.TMP/'v2'
RECEIPT='5a0f7403fb9c2b353f6dbd0cae56f840b414a9184fa1f5ce786c066bd675aec9'
receipt=g.json.loads(g.trusted(ROOT/'metadata.json',RECEIPT))
g.need(receipt['proof']==proof and receipt['changes']==proof['changes'],'compiled sources')
ORDER=['evidence34.select','rule53.transform','share_calibration.estimate','evidence34.route','answer_risk.attach','feat65.summary']
INVALID={'emptydoc','emptyresponse','null-byte'}

def invoke(verify,tag,a,d):
    actual=[]
    def hook(frame,event,arg):
        if event!='return' or frame.f_back is None or frame.f_back.f_code is not verify.__code__:return
        label=frame.f_globals.get('__name__','')[8:]+'.'+frame.f_code.co_name
        if label in ORDER or label=='product.validate':actual.append((label,g.canonical(arg)))
    g.need(sys.getprofile() is None,'profile conflict')
    sys.setprofile(hook)
    try:
        try:v=verify(a,d,backend='compact')
        except (ValueError,OverflowError) as e:
            g.need(tag in INVALID and [k for k,_ in actual]==['product.validate'],'error '+tag)
            return dict(exception=type(e).__name__,reason=str(e))
    finally:sys.setprofile(None)
    g.need(tag not in INVALID and [k for k,_ in actual]==['product.validate']+ORDER,'direct calls '+tag)
    from spanver import feat65 as ft,rule53
    meta=v['meta']
    g.need(meta['method']==meta['path'] and meta['rule_variant']==rule53.NAME==prep.meta['method'],'method')
    g.need(meta['reliability']==round(1-v['answer_risk'],6) and meta['n_spans']==len(v['spans']),'raw metadata')
    g.need(meta['tokens']==len(a.split()) and meta['token_feature_schema']==ft.SCHEMA
           and len(meta['token_feature_means'])==5 and all(map(math.isfinite,meta['token_feature_means'])),'means')
    for item in v['spans']:g.need(0<=item['start']<=item['end']<len(a),'offset')
    tokens=list(ft.iter_tokens(a,d))
    g.need(len(tokens)==meta['tokens'],'tokens')
    for (b,e,x),match in zip(tokens,re.finditer(r'\S+',a)):
        g.need((b,e)==(match.start(),match.end()-1) and len(x)==5 and all(map(math.isfinite,x)),'five features')
    meta.pop('elapsed_ms')
    return dict(steps=actual,result=v,tokens=tokens)
def direct_cases():
    for k,(a,d) in PAIRS.items():yield (a,d)
    for phrase in ('На левом берегу рабочие заменили 17 фонарей.', 'Рейс в Читу отложили до 3 сентября.',
                   'Прокат закрыт. В кассе работают 3 человека.', 'Суммарная масса тары составляет 16 кг.'):
        words=phrase.split()
        for pos in range(len(words)):
            for new in ('22','22,0','нет','января','запрещено','июня','Валерия','разрешено','🪕','век'):
                changed=' '.join(words[:pos]+[new]+words[pos+1:])
                yield changed,phrase
    for p in ('примерно ', 'менее ', 'около ', 'ровно ', '', 'не '):
        for q in ('2,5','2.5','2','17'):
            yield 'Стоимость северной поездки '+p+q+' руб.','Северная поездка стоит 2,5 руб.'
    for k in ('memo-digits','memo-negative','negative','brief','memo-case'):
        a,d=PAIRS[k]
        for extra in (' Дополнение.',' Дата 29 февраля.',' Нет данной информации.', ' Класс не перенесли.'):
            yield a+extra,d
def notice_cases():
    stems=('нет информации','не указано','отсутствуют','недостаточные','нельзя сказать',
           'невозможно','уточните','нет таких общих сведений','не нашли','не раскрыто','не представлено',
           'Уточнить','ᲆтекст','пусто','описание','неопределено','нетто','доступно')
    for item in stems:
        for v in (item,item.upper(),item.title(),item.swapcase(),item.replace('т','ᲄ')):
            for lead in ('','𞀰🫖','В строке. ','\r\n'):
                yield lead+v+'!','Решение передали мэрии утром.'
def align_scope(ft,ev,changed):
    a,d=PAIRS['memo-digits']
    copies=(a+'#')[:-1],(d+'#')[:-1]
    g.need(copies[0] is not a and copies[1] is not d,'independent strings')
    g.need(ft._bound65(a,d) is None,'fresh scope')
    try:
        with ft.alignment_scope(a,d):
            frame=ft._bound65(a,d)
            g.need(frame is not None and ft._bound65(*copies) is None,'scope identity')
            first=ev.direct(a,d)
            g.need(first and len(first)==1,'synthetic changed number')
            result=g.canonical(first)
            first[0]['risk']=0.
            first.clear()
            reused=getattr(frame,'terms65',None)
            if changed:g.need(reused is not None and len(reused)==3,'only structural sharing')
            with ft.alignment_scope(*copies):
                inner=ft._bound65(*copies)
                g.need(inner is not frame and ft._bound65(a,d) is None,'nested identity')
                g.need(g.canonical(ev.direct(*copies))==result,'nested result')
            g.need(ft._bound65(a,d) is frame and getattr(inner,'terms65',None) is None,'nested release')
            g.need(g.canonical(ev.direct(a,d))==result and g.canonical(ev.direct(*copies))==result,'fresh result')
            if changed:g.need(frame.terms65 is reused,'scope reuse')
            raise RuntimeError('synthetic')
    except RuntimeError as e:g.need(str(e)=='synthetic','propagation')
    g.need(ft._bound65(a,d) is None and frame.answer is frame.document is frame.fast is frame.aligned is None
           and getattr(frame,'terms65',None) is None,'final release')
    return result
def api(mod):
    public=sorted(getattr(mod,'__all__',[x for x in vars(mod) if not x.startswith('_')]))
    g.need(set(public)<=set(dir(mod)),'dir '+mod.__name__)
    funcs={}
    for k in public:
        x=getattr(mod,k)
        if getattr(x,'__module__','')==mod.__name__ and callable(x):
            signature=inspect.signature(x)
            key=mod.__name__+'.'+k
            special={'spanver.evidence34.load':('path','evidence34.zlib',Path),
                     'spanver.product.verify':('head','model_head.json',str)}
            if key in special:
                param,leaf,kind=special[key]
                p=signature.parameters[param]
                expected=kind(Path(mod.__file__).with_name(leaf))
                g.need(type(p.default) is type(expected) and p.default==expected,'exact local resource '+key)
                relative=kind(Path('spanver')/leaf)
                signature=signature.replace(parameters=[
                    item.replace(default=relative) if item.name==param else item
                    for item in signature.parameters.values()])
            funcs[k]=[str(signature),getattr(x,'__doc__',None)]
    return g.canonical((public,funcs))
def detailed_pairs():
    for a,d in direct_cases():yield a,d
    for k in ('memo-none','memo-word','near','notice','unicode','punct'):
        a,d=PAIRS[k]
        yield '## Заголовок\n'+a,'## Новый раздел\n'+d+'\n## Закрытие\n'
    yield 'а'*800+' б'*3, 'А'*800+' б в'
    yield ' '.join(str(i) for i in range(8300)), ' '.join(str(i) for i in range(8270))
    yield 'Kİıſ Ёж 0.5, 3.14 👟', 'Kİıſ. ёж 3.14'
def signal_cases(table):
    for item in ('нет сейчас ответа','контекст','однако','в частности','не','могли','да,','третий',
                 ';','«образец»','согласно','цель','затрудняюсь','это связано','не могу','только взгляд'):
        yield item
    for group in table:
        for raw in group:
            for value in (raw,raw.upper(),raw.title(),raw.swapcase()):
                yield value
                yield 'тема: '+value+'а, 11.'
                yield '🔗'+value+' \u1c84'
    for a,d in PAIRS.values():yield a;yield d
def extensions(ev,sw,ft,changed):
    source=stage.patterns(files[stage.SW].decode())
    texts=stage.ast.literal_eval(source[1])
    originals=[re.compile(expr,re.I) for expr in texts]
    alphabet=frozenset(map(chr,range(128)))|frozenset(map(chr,range(1040,1104)))|frozenset('Ёё—–…«»\u00a0')
    table=source[2]
    if changed:
        g.need(alphabet==sw._SAFE65 and tuple(sw._SOURCE65)==tuple(texts) and sw._PREFIX65==table,'bound expressions')
    initials=set(''.join(x for row in table for x in row))
    for letter in sorted(initials):
        matcher=re.compile(re.escape(letter),re.I)
        for c in sorted(alphabet):
            g.need(bool(matcher.fullmatch(c))==(c.casefold()==letter),'casefold closure')
    flags=[]
    shared=[None]*12
    for s in signal_cases(table):
        original=[int(bool(x.search(s))) for x in originals]
        if changed:
            fresh=[None]*12
            g.need(sw._scan65(s,fresh)==original and sw._scan65(s,shared)==original,'isolated flags')
            if not set(s)<=alphabet:g.need(all(fresh),'fallback all')
            g.need(sw._signal_flags65(s)==original,'public branch')
        else:g.need([int(bool(x.search(s))) for x in sw._SIGNALS]==original,'old reference')
        flags.append(original)
    match_counts=list(map(sum,zip(*flags)))
    g.need(all(match_counts),'all signals exercised')
    detail=[]
    for a,d in detailed_pairs():
        # First use the normal compact request scope. Compare to the independent original outside it.
        with ft.alignment_scope(a,d):current=ev.align(a,d)
        previous=ev.align(a,d)
        g.need(g.js(current)==g.js(previous),'align equality')
        detail.append(g.canonical(current))
    g.need(type(sw._SIGNALS) is list and sw._SIGNALS is ev._SIGNALS and len(sw._SIGNALS)==12,'actual list')
    g.need([(p.pattern,p.flags)for p in sw._SIGNALS]==[(p.pattern,p.flags)for p in originals],'published patterns')
    actual=sw._SIGNALS
    marker=actual[0]
    try:
        actual[0]=actual[1]
        g.need(ev._SIGNALS[0] is actual[1],'shared mutable exposure')
        if changed:g.need(sw._signal_flags65('контекст')[0]==1,'public signal state')
    finally:actual[0]=marker
    from spanver import compact_claims as cc
    g.need(cc._SIGNALS is actual,'independent public consumer')
    shapes={}
    compact={}
    for k in ('near','memo-word','memo-vary','notice','unicode','ordered'):
        a,d=PAIRS[k]
        sm={(0,len(a)-1):.28}
        with ft.alignment_scope(a,d):joint=ev.shape(a,d),ev.shape(a,d,sm)
        g.need(g.js(joint)==g.js((ev.shape(a,d),ev.shape(a,d,sm))),'semantic shapes')
        shapes[k]=g.canonical(joint)
        toy={'whole':{'base':[0.,.1,.25],'rounds':[]},'part':{'base':[.2,.11],'rounds':[]},
             'cut':.46,'part_cut':.39}
        compact[k]=g.canonical((sw.features(a,d),cc.encode(a,d),cc.compact(a,d,toy)))
    return dict(signals=g.canonical(flags),match_counts=match_counts,signal_cases=len(flags),
                alphabet_checks=len(alphabet)*len(initials),align_count=len(detail),
                align=g.canonical(detail),shapes=shapes,compact=compact,support=api(sw))

def trial(root,src):
    g.isolate(root,src)
    try:
        from spanver.module import verify as legacy
        prior=sorted(n for n in sys.modules if n.startswith('spanver.'))
        g.need('spanver.product' not in prior and 'spanver.feat65' not in prior,'preliminary imports')
        from spanver.product import verify
        rows={}
        for k in list(PAIRS)+list(reversed(PAIRS)):
            test=invoke(verify,k,*PAIRS[k])
            value=g.js(test)
            g.need(k not in rows or rows[k]==value,'repeat '+k)
            rows[k]=value
        from spanver import evidence34 as ev,product,feat65 as ft,rule53,lean_terms65 as lt,support_windows as sw
        advanced=extensions(ev,sw,ft,src is out)
        g.need(ev.select is product.select and ev.route is product.route and
               ev._SIGNALS is sw._SIGNALS and ev.divide is sw.divide and ev.run is sw.run,'links')
        g.need(ev.CLAIM is ev.CLAIM and ev.NOTICE is lt.NOTICE and ev.DIGIT is lt.DIGIT,'patterns')
        g.need(g.canonical(ev._FAST_PARAMS)==prep.meta['fast'],'same weights')
        scope=align_scope(ft,ev,src is out)
        surface={m.__name__:api(m)for m in (ev,ft,lt,product,rule53)}
        direct=[]
        for a,d in direct_cases():
            value=ev.direct(a,d)
            g.need(value==ev.direct(a,d),'repeat direct')
            if a.strip() and d.strip() and a.strip() not in d and len(a)<=2500 and len(d)<=24000:
                g.need(value==lt._continue_direct65(a,d),'callable continuation')
            direct.append((value,ev.same_quantity(a,d),ev.claims(a)))
        notice=[]
        for a,d in notice_cases():
            matched=ev.NOTICE.search(a)
            if matched:g.need(re.search(stage.PREFILTER,a,re.I) is not None,'necessary prefix')
            notice.append((bool(matched),ev.direct(a,d)))
        return dict(advanced=advanced,prior=prior,surface=surface,scope=scope,rows=rows,
                   direct=g.js(direct),direct_count=len(direct),notice=g.js(notice),
                   notice_count=len(notice),notice_matches=sum(x[0] for x in notice))
    finally:
        g.clear_app()
        sys.path.remove(str(root))
def main():
    controls,negative,limits=prep.synthetic(),prep.mutations(),prep.estimate()
    original=trial(g.PREV,files)
    new=trial(ROOT,out)
    for k in PAIRS:g.need(original['rows'][k]==new['rows'][k],'case '+k)
    for k in original:g.need(original[k]==new[k],'parity '+k)
    rows=new.pop('rows')
    for k in ('direct','notice'):new[k]=g.H(new[k])
    return dict(stage=stage.registered(),input=RECEIPT,python=sys.version.split()[0],
        source=proof['changes'],matches=True,cases=len(PAIRS),exceptions=sorted(INVALID),
        each_variant=2*len(PAIRS),valid_each_variant=2*(len(PAIRS)-len(INVALID)),
        steps=ORDER,outputs={k:g.H(v) for k,v in rows.items()},additional=new,
        static_adapters=controls,reject=negative,size=limits,timing=False)
if __name__=='__main__':print(g.js(main()).decode())
