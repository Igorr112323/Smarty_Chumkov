"""Client assertions shared between the small in-process probe and future real subprocesses."""
from probe65 import *
def stage(root,tier):
    inputs=mkdir(root/'inputs')
    descriptors=demo.descriptors(tier,lambda name,b:put(inputs/name,b))
    emit(inputs/'spec.json',descriptors)
    return descriptors
def cases(root):
    inputs=root/'inputs'
    spec=read(inputs/'spec.json')
    texts={}
    manifest={}
    for row in spec['valid']:
        pair=[]
        for k in ('answer','document'):
            field=row[k]
            raw=local(inputs/field['path'],field['sha'])
            value=raw.decode('utf-8-sig')
            need(len(value)==field['len'] and H(demo.lf(value).encode())==field['ui_sha'],'input text')
            pair.append(value)
        key=row['id']
        manifest[key]=row
        texts[key]=tuple(pair)
    return inputs,spec,manifest,texts
def run_checks(root,folder,reference,invoke,debug=False):
    inputs,spec,idx,text=cases(root)
    results={}
    def invoke_one(k,args,expected=0,key=None):
        out,err,rec=invoke([str(x) for x in args])
        rec.update(stdout=put(folder/(k+'.out'),out),stderr=put(folder/(k+'.err'),err),want=expected)
        try:
            need(rec['exit']==expected and not rec['timeout'],'CLI exit code')
            if key is not None:
                rec.update(compare(strict(out),reference['rows'][key],*text[key]))
            elif k=='version':
                need(out.decode().strip()=='spanver 0.2.3','CLI version')
            elif k=='lexical':
                v=strict(out)
                need(isinstance(v.get('spans'),list) and scalar(v.get('answer_risk')),'historical backend')
            else:need(expected==2 and bool(strict(out).get('error')),'CLI rejection')
            rec['ok']=True
        except Exception as e:
            rec.update(ok=False,failure=show_error(e))
        emit(folder/(k+'.json'),rec)
        results[k]=rec
    labels=('literal','unicode','prefix','veto') if debug else tuple(idx)
    def file(a,d):return ['verify','--answer-file',a,'--document-file',d,'--json']
    def raw(a,d):return ['verify','--answer-text',a,'--document-text',d,'--json']
    invoke_one('version',['--version'])
    for key in labels:
        q=idx[key]
        invoke_one('file-'+key,file(inputs/q['answer']['path'],inputs/q['document']['path']),key=key)
        if q['may_cli_text']:invoke_one('text-'+key,raw(*text[key]),key=key)
    for field in ('answer','document'):
        for q in spec['invalid']:
            if debug and (q['id']!='notutf8' or field!='answer'):continue
            paths={k:inputs/idx['literal'][k]['path'] for k in ('answer','document')}
            local(inputs/q['path'],q['sha'])
            paths[field]=inputs/q['path']
            invoke_one('reject-'+field+'-'+q['id'],file(paths['answer'],paths['document']),2)
    if not debug:
        a='Заказ принят в понедельник.'
        invoke_one('lexical',raw(a,a)+['--backend','lexical'])
        invoke_one('missing-weights',raw(a,a)+['--backend','model'],2)
    return finish(folder,results)
def service_checks(root,folder,reference,page,debug=False):
    source,spec,idx,text=cases(root)
    results={}
    def test(k,verb='POST',path='/verify',expect=200,body=None,key=None,**opts):
        rec=dict(method=verb,path=path,want=expect)
        try:
            b,checks=fetch(verb,path,expect,body,**opts)
            rec.update(checks)
            need(put(folder/(k+'.body'),b)==rec['body_sha'],'receipt')
            if key:rec.update(compare(strict(b),reference['rows'][key],*text[key]))
            if k=='health':need(strict(b)==dict(status='ok',service='spanver',backend='compact'),'HTTP health')
            if k=='page':need(H(b)==page,'HTTP page')
            rec['ok']=True
        except Exception as e:
            rec.update(ok=False,failure=show_error(e))
        emit(folder/(k+'.json'),rec)
        results[k]=rec
    test('health','GET','/health')
    test('page','GET','/')
    records={k:dict(answer=x[0],document=x[1]) for k,x in text.items()}
    for k in (('literal','unicode','prefix','veto') if debug else tuple(text)):
        test('post-'+k,body=records[k],key=k)
    test('bom',body=b'\xef\xbb\xbf'+js(records['unicode']),key='unicode')
    test('missing',expect=400,body={'document':'Договор составлен в среду.'})
    if not debug:
        for field in ('answer','document'):
            for invalid in spec['invalid']:
                info=dict(records['amount'])
                blob=local(source/invalid['path'],invalid['sha'])
                if invalid['id']=='notutf8':
                    info[field]='__BAD__'
                    body=js(info).replace(b'__BAD__',blob)
                else:
                    info[field]=blob.decode()
                    body=info
                status=413 if invalid['id'] in ('chars','bytes') else 400
                test('reject-'+field+'-'+invalid['id'],expect=status,body=body)
        test('no-route','GET','/not-a-route',404)
        test('other-origin',expect=403,body=b'{}',origin='http://127.0.0.1:8766')
        test('mime',expect=415,body=b'{}',mime='text/plain')
        test('array',expect=400,body=b'[]')
        test('syntax',expect=400,body=b'{')
        test('type',expect=400,body=dict(answer=False,document='Отчёт принят.'))
    return finish(folder,results)
def finish(folder,results):
    ok=[k for k,v in results.items() if v['ok']]
    failed={k:v.get('failure') for k,v in results.items() if not v['ok']}
    total=len(results)
    outcome=dict(ok=bool(total) and len(ok)==total,passed=len(ok),total=total,failed=failed,
                 successful=ok,records={k:stamp(v) for k,v in results.items()})
    emit(folder/'complete.json',outcome)
    return outcome
def equivalent(result,reference):
    return {k:q['stable'] for k,q in result['rows'].items()}=={k:q['stable'] for k,q in reference['rows'].items()}
def metadata_log(d):
    return {k:d[k] for k in ('python','inputs','changed','order_checked','controls','integration_discriminated','mapping')}
