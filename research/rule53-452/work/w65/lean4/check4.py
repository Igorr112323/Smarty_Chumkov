"""L4.1 — signed synthetic parity and genuine runtime bindings from the public modules."""
from pathlib import Path
import copy,inspect,io,math,re,sys,json
sys.path.insert(0,str(Path.cwd()))
import guard4 as g
g.trusted(g.HERE/'runtime4.py','4b606770f5940e1c480bb7f38b16e154f086de872d7e64f401f5d61c8f44c16e')
import runtime4 as rt
from runtime4 import PAIRS,prep
canonical,need,js=g.canonical,g.need,g.js
ORDER=list(rt.ORDER)
INVALID={'emptydoc','emptyresponse','null-byte'}
def invoke(verify,tag,a,d,links,inputs):
    actual=[]
    def hook(frame,event,arg):
        if event not in ('return','call') or frame.f_back is None or frame.f_back.f_code is not verify.__code__:return
        for label,fn in links.items():
            if frame.f_code is fn.__code__:
                if event=='call':inputs.append((label,g.canonical(frame.f_locals)))
                else:actual.append((label,g.canonical(arg)))
                break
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
        if (getattr(x,'__module__','') or '').startswith('spanver.') and callable(x):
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
    return g.canonical((public,funcs,mod.__doc__))
class File:
    def __init__(self,data):self.data=data; self.reads=0
    def is_file(self):return self.data is not None
    def read_bytes(self):
        self.reads+=1
        if self.data is None:raise FileNotFoundError('synthetic')
        if self.data is False:raise PermissionError('synthetic')
        return self.data
    def read_text(self,encoding):
        with io.TextIOWrapper(io.BytesIO(self.read_bytes()),encoding=encoding) as r:return r.read()
def attempt(fn,*args):
    try:return fn(*args)
    except (ValueError,KeyError,PermissionError,FileNotFoundError) as exc:
        return {'type':type(exc).__name__,'error':str(exc)}
def curves(cal):
    raw=prep.files['spanver/share_calibration.json']
    original=cal.FILE
    a,d=PAIRS['number']
    altered={'signal_schema':'sentence-copy-novelty-v1','curves':{'lexical':{'intercept':.22,'slope':.51}},
             'accepted_backends':{'lexical':True}}
    cases={'original':raw,'mutated':js(altered),'format':b'\r\n'+raw+b'\r','absent':None,'permission':False,
           'encoding':b'{\xff}','invalid':b'{','empty':b'{}','bom':b'\xef\xbb\xbf'+raw}
    matrix={}
    try:
        for k,payload in cases.items():
            path=cal.FILE=File(payload)
            values=[attempt(cal.estimate,a,d),attempt(cal.predict,.61),attempt(cal.validation_accepted)]
            need(path.reads==(0 if payload is None else 3),'curve reads '+k)
            matrix[k]=values
        path=cal.FILE=File(raw)
        reader=getattr(cal,'_payload65',lambda:json.loads(cal.FILE.read_text(encoding='utf-8')))
        first=reader()
        saved=canonical(first)
        first['curves']['lexical']['slope']='mutated'
        first.clear()
        other=reader()
        need(canonical(other)==saved and first is not other and path.reads==2,'no shared result')
        path.data=js(altered)
        third=reader()
        need(third==altered and path.reads==3,'reread')
        matrix['reread']=[other,third]
        for k in ('invalid','permission','encoding','bom'):
            need(all(type(x) is dict and 'error' in x for x in matrix[k]),'expected failure '+k)
    finally:cal.FILE=original
    return {k:canonical(v) for k,v in matrix.items()}

def detailed_pairs():
    for a,d in direct_cases():yield a,d
    for k in ('memo-none','memo-word','near','notice','unicode','punct'):
        a,d=PAIRS[k]
        yield '## Заголовок\n'+a,'## Новый раздел\n'+d+'\n## Закрытие\n'
    yield 'а'*800+' б'*3, 'А'*800+' б в'
    yield ' '.join(str(i) for i in range(8300)), ' '.join(str(i) for i in range(8270))
    yield 'Kİıſ Ёж 0.5, 3.14 👟', 'Kİıſ. ёж 3.14'

def independent(a,d,row):
    from spanver import evidence34 as ev,rule53 as rule,share_calibration as cal,feat65 as ft
    raw=copy.deepcopy(ev.select(a,d))
    spans=rule.transform(copy.deepcopy(raw),a,d)
    value,metadata=cal.estimate(a,d)
    route=ev.route(a,d)
    summary=ft.summary(a,d)
    expected=copy.deepcopy(metadata)
    need(not set(metadata)&set(summary),'separate metadata')
    expected.update(summary)
    risk=round(max((float(x['risk']) for x in spans),default=0.),4)
    result=dict(spans=spans,answer_risk=risk,ai_share=value,meta=dict(
        answer_len=len(a),doc_len=len(d),n_spans=len(spans),backend='compact',method=route,**expected,
        offsets='unicode-zero-based-inclusive',reliability=round(1-risk,6),ai_share_definition='noncopy_sentence_fraction',
        ai_authorship_verified=False,path=route,rule_variant=rule.NAME))
    steps=dict(row['steps'])
    for k,t in [('evidence34.select',raw),('rule53.transform',spans),('feat65.summary',summary)]:
        need(steps[k]==canonical(t),'actual direct return '+k)
    need(js(result)==js(row['result']),'independent compact output')
    return canonical(result)
def more(ft,ev,cal,lt):
    direct=[]
    for a,d in direct_cases():
        value=ev.direct(a,d)
        need(value==ev.direct(a,d),'direct result')
        if a.strip() and d.strip() and a.strip() not in d and len(a)<=2500 and len(d)<=24000:
            need(value==lt._continue_direct65(a,d),'direct fallthrough')
        direct.append((value,ev.same_quantity(a,d),ev.claims(a)))
    aligned=[]
    for a,d in detailed_pairs():
        with ft.alignment_scope(a,d):bound=ev.align(a,d)
        need(js(bound)==js(ev.align(a,d)),'independent shape')
        aligned.append(canonical(bound))
    notice=[(bool(ev.NOTICE.search(a)),ev.direct(a,d)) for a,d in notice_cases()]
    return dict(direct=canonical(direct),notice=canonical(notice),align=canonical(aligned),counts=[len(direct),len(notice),len(aligned)],
                curves=curves(cal),scope=align_scope(ft,ev,True))
def trial(key):
    root=rt.open_tree(key)
    try:
        from spanver.module import verify as legacy
        need(sorted(n for n in sys.modules if n.startswith('spanver.'))==
             sorted(rt.profiles['memo-copy']['prior']),'same preliminary import')
        from spanver.product import verify
        links=rt.api(key)
        from spanver import product,rule53,evidence34 as ev,feat65 as ft,share_calibration as cal,answer_risk as risk
        need(verify is product.verify,'public verify')
        functions={'product.validate':product.validate,**links}
        rows={}
        calls={}
        for k in list(PAIRS)+list(reversed(PAIRS)):
            inputs=[]
            row=invoke(verify,k,*PAIRS[k],functions,inputs)
            need([z[0] for z in inputs]==(['product.validate'] if k in INVALID else ['product.validate']+ORDER),
                 'actual direct arguments')
            if k not in INVALID:
                tok=row['tokens']
                means=[math.fsum(item[2][j] for item in tok)/len(tok) for j in range(5)]
                need(max(abs(x-y) for x,y in zip(means,row['result']['meta']['token_feature_means']))<=1e-10,'mean')
            need(canonical(row)==rt.recorded[k],'exact prior signed synthetic output '+k)
            need(k not in rows or rows[k]==js(row),'repeat result '+k)
            need(k not in calls or calls[k]==js(inputs),'repeat argument '+k)
            rows[k]=js(row);calls[k]=js(inputs)
        check={}
        for k in ('copy','number','fragment','notice','unicode','newlines','decimal','memo-digits','memo-word',
                  'memo-none','memo-short','dense','long'):
            check[k]=independent(*PAIRS[k],json.loads(rows[k]))
        from spanver import support_windows as sw,lean_terms65 as lt
        need(ev._SIGNALS is sw._SIGNALS and ev.divide is sw.divide and ev.run is sw.run,'support_windows')
        surface={m.__name__:api(m) for m in (ev,ft,risk,rule53,cal,product,sw,lt)}
        helpers=more(ft,ev,cal,lt)
        return dict(rows=rows,inputs=calls,surface=surface,independent=check,helpers=helpers,owners=rt.owners(links))
    finally:rt.close(root)
def main():
    bad=prep.reject()
    adapters=prep.extras()
    base=trial('v2')
    new=trial('a')
    before=base.pop('owners');after=new.pop('owners')
    for name,values in base.items():
        need(values.keys()==new[name].keys(),'same controls')
        for k in values:need(values[k]==new[name][k],'parity '+name+' '+k)
    rows={k:g.H(v) for k,v in new.pop('rows').items()}
    inputs={k:g.H(v) for k,v in new.pop('inputs').items()}
    need(rows==rt.recorded,'public prior')
    return dict(version='L4.1-a',executable=sys.version.split()[0],receipt=rt.RECEIPT,
             approved_program=prep.proof['program'],direct_codes=ORDER,owners=dict(before=before,after=after),
             samples=len(PAIRS),per_variant=2*len(PAIRS),rejected_inputs=sorted(INVALID),timing=False,
             matches=True,result_sha=canonical(rows),argument_sha=canonical(inputs),more=new,
             negative=bad,static_adapters=adapters)
if __name__=='__main__':print(js(main()).decode())
