"""Independent transport and metadata assertions. Uses only the staged package and invented texts."""
from integrity65 import *
from tape65 import *
import copy
import specimens65 as demo
from contextlib import contextmanager,redirect_stdout,redirect_stderr
import threading,http.client,http.server,socket,socketserver
def scalar(x):
    return type(x) in (int,float) and math.isfinite(x) and 0<=x<=1
def score(parts):
    return round(min(1.,max(0.,max((float(q['risk']) for q in parts),default=0.))),4)
def reliability(x):return round(1-x,6)
def stable(r):
    return {**r,'meta':{k:v for k,v in r['meta'].items() if k!='elapsed_ms'}}
def routing(meta,route,variant):
    need(type(route) is str and route in ('ranker','stream','alignment','forest'),'invalid reference route')
    need(type(variant) is str and variant and variant==variant.strip() and variant.isprintable(),'invalid reference variant')
    need(type(meta.get('path')) is str and meta['path']==meta.get('method')==route,'meta.path differs from independent route or method')
    need(type(meta.get('rule_variant')) is str and meta['rule_variant']==variant,'meta.rule_variant differs from rule53.NAME')
def validate(r,a,d,route,variant):
    need(set(r)=={'ai_share','answer_risk','meta','spans'} and type(r['spans']) is list,'result layout')
    m=r['meta']
    validate_features(m,a)
    routing(m,route,variant)
    need(type(m['n_spans']) is int and m['n_spans']==len(r['spans']),'stale n_spans')
    need(scalar(r['answer_risk']) and r['answer_risk']==score(r['spans']),'stale answer_risk')
    need(scalar(m['reliability']) and m['reliability']==reliability(r['answer_risk']),'stale reliability')
    need(type(m['elapsed_ms']) in (int,float) and math.isfinite(m['elapsed_ms']) and m['elapsed_ms']>=0,'elapsed')
    need((m['answer_len'],m['doc_len'])==(len(a),len(d)) and m['offsets']=='unicode-zero-based-inclusive','lengths')
    need(m['backend']=='compact' and m['method'] in ('ranker','stream','alignment','forest'),'method is a route')
    need((m['method']=='stream')==(len(a)>3500 or len(d)>24000),'route threshold')
    need(m['ai_authorship_verified'] is False and m['ai_share_definition']=='noncopy_sentence_fraction','estimator')
    need(scalar(r['ai_share']) and scalar(m['ai_share_raw']),'signal')
    end=-1
    for q in r['spans']:
        l,b=q['start'],q['end']
        need(type(l)==type(b)==int and end<l<=b<len(a),'span order or coordinates')
        need(scalar(q['risk']) and scalar(q['confidence']) and type(q['type']) is str and q['type'],'span data')
        end=b
    return stamp(stable(r))
def compare(r,reference,a,d):
    v=validate(r,a,d,reference['route'],reference['rule_variant'])
    need(reference['meta_path']==reference['route'],'reference path')
    need(v==reference['stable'],'client result differs after removing only elapsed_ms')
    return dict(stable=v,spans=len(r['spans']),risk=r['answer_risk'],route=r['meta']['method'],
                meta_path=r['meta']['path'],rule_variant=r['meta']['rule_variant'])
def restore_positions(a):
    marks=[]
    for m in re.finditer(r'\r\n|[\r\n]|[^\r\n]',a):
        marks.append((m.start(),m.end()-1))
    need(len(marks)==len(demo.lf(a)) and marks[0][0]==0 and marks[-1][-1]==len(a)-1,'line mapping')
    return marks
def projection(cases,outputs):
    a,d=cases['unicode']
    b,e=cases['linefeeds']
    need(demo.lf(a)==b and demo.lf(d)==e and a!=b and d!=e,'LF counterpart')
    src=outputs['unicode']
    dst=outputs['linefeeds']
    marks=restore_positions(a)
    translated=[]
    for q in dst['spans']:
        l,u=marks[q['start']][0],marks[q['end']][1]
        need(demo.lf(a[l:u+1])==b[q['start']:q['end']+1],'reverse quote')
        translated.append({**q,'start':l,'end':u})
    def spans(lst):return [[q['start'],q['end']] for q in lst]
    return dict(original=spans(src['spans']),browser_input=spans(dst['spans']),projected=spans(translated),
                lengths=[len(a),len(b),len(d),len(e)],nonempty=bool(dst['spans']) and bool(src['spans']),
                direct_intervals_equal=spans(src['spans'])==spans(dst['spans']),
                reconstructed_intervals_equal=spans(src['spans'])==spans(translated),
                all_span_fields_match=src['spans']==translated,risk_equal=src['answer_risk']==dst['answer_risk'],
                share_equal=src['ai_share']==dst['ai_share'],input_only=True)
def stale_controls(r,a,d,raw,route,variant):
    samples=[]
    n=len(raw)
    risk=score(raw)
    changes=[('n_spans',n,'stale n_spans'),('answer_risk',risk,'stale answer_risk'),
             ('reliability',reliability(risk),'stale reliability')]
    for k,before,reason in changes:
        fake=copy.deepcopy(r)
        obj=fake if k=='answer_risk' else fake['meta']
        if before==obj[k]:continue
        obj[k]=before
        try:validate(fake,a,d,route,variant)
        except ValueError as e:
            need(str(e)==reason,'unexpected rejection')
            samples.append(k)
        else:raise AssertionError('accepted stale '+k)
    return samples
def expected_result(a,d,transformed,value,route,variant,meta):
    need(not {'path','rule_variant'}.intersection(meta),'route metadata must be supplied independently')
    risk=score(transformed)
    return dict(spans=transformed,ai_share=value,answer_risk=risk,meta=dict(answer_len=len(a),doc_len=len(d),
        n_spans=len(transformed),backend='compact',method=route,**meta,offsets='unicode-zero-based-inclusive',
        reliability=reliability(risk),ai_share_definition='noncopy_sentence_fraction',ai_authorship_verified=False,
        path=route,rule_variant=variant))
def exact_public(output,a,d,route,variant,expected,transformed):
    public=validate(output,a,d,route,variant)
    need(public==stamp(expected) and js(output['spans'])==js(transformed),'public result does not match transformation')
    return public
def witness(a,d,technical,observe,tape_path,variant):
    need(not technical,'C65.3 requires reviewed feature release for execution')
    from spanver import product,evidence34,rule53,share_calibration,feat65,answer_risk
    need(type(rule53.NAME) is str and rule53.NAME==variant,'imported versus approved rule53.NAME')
    raw=copy.deepcopy(evidence34.select(a,d))
    transformed=copy.deepcopy(rule53.transform(copy.deepcopy(raw),a,d))
    value,meta=share_calibration.estimate(a,d)
    route=evidence34.route(a,d)
    features,tape=describe(feat65,a,d,tape_path)
    need(not set(features)&set(meta),'duplicate summary fields')
    meta={**meta,**features}
    risk=score(transformed)
    expected=expected_result(a,d,transformed,value,route,variant,meta)
    funcs={f.__code__:k for k,f in [('select',evidence34.select),('transform',rule53.transform),('estimate',share_calibration.estimate),
                ('route',evidence34.route),('attach',answer_risk.attach),('summary',feat65.summary)]}
    stages=[]
    returns={}
    def trace(frame,event,arg):
        if event!='return' or frame.f_code not in funcs or frame.f_back is None or frame.f_back.f_code is not product.verify.__code__:return
        op=funcs[frame.f_code]
        stages.append(op)
        if op in ('select','transform','summary'):returns[op]=js(arg)
    if observe:
        need(sys.getprofile() is None,'profile already installed')
        sys.setprofile(trace)
    try:output=product.verify(a,d,backend='compact')
    finally:
        if observe:sys.setprofile(None)
    if observe:
        need(call_order(stages),'public call sequence')
        need(returns==dict(select=js(raw),transform=js(transformed),summary=js(features)),'evidence order')
    need(type(rule53.NAME) is str and rule53.NAME==variant,'rule53.NAME changed')
    public=exact_public(output,a,d,route,variant,expected,transformed)
    rejected=stale_controls(output,a,d,raw,route,variant)
    return output,dict(stable=public,raw=raw,transformed=transformed,route=route,observed=stages,tape=tape,
        meta_path=output['meta']['path'],rule_variant=output['meta']['rule_variant'],
        before=dict(n_spans=len(raw),risk=score(raw),reliability=reliability(score(raw))),
        after=dict(n_spans=len(transformed),risk=risk,reliability=reliability(risk)),
        raw_changed=js(raw)!=js(transformed),stale_fields_rejected=rejected)
def direct(folder,technical,tier,variant):
    examples={k:(a,d) for k,a,d in demo.pairs(tier)}
    smoke={k for k,a,d in demo.pairs('quick')}
    outputs={}
    meta={}
    for key,(a,d) in examples.items():
        raw,record=witness(a,d,technical,key in smoke,folder/(key+'.tokens.bin'),variant)
        record['output_sha']=emit(folder/(key+'.json'),raw)
        outputs[key]=raw
        meta[key]=record
    controls=Counter(k for r in meta.values() for k in r['stale_fields_rejected'])
    import spanver
    need(spanver.__version__=='0.2.3','incorrect version')
    origins={}
    package=folder.parent/'package'
    for name,m in list(sys.modules.items()):
        if name=='spanver' or name.startswith('spanver.'):
            path=clean(Path(m.__file__),package)
            need(path.suffix=='.py','unexpected module type')
            origins[name]=dict(path=path.relative_to(package).as_posix(),sha256=H(local(path)))
    report=dict(python='.'.join(map(str,sys.version_info[:3])),inputs=len(meta),rows=meta,origins=origins,
        changed=sum(r['raw_changed'] for r in meta.values()),order_checked=sum(bool(r['observed']) for r in meta.values()),
        controls=dict(controls),integration_discriminated=all(controls[k]>0 for k in ('n_spans','answer_risk','reliability')),
        mapping=projection(examples,outputs))
    emit(folder/'direct.json',report)
    return report
def port_free():
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        sock.bind(LOCAL)
@contextmanager
def embedded_server():
    from spanver.api import Handler
    port_free()
    class Owned(http.server.ThreadingHTTPServer):
        def server_bind(self):
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            self.socket.bind(LOCAL)
            self.server_name,self.server_port=LOCAL
    with Owned(LOCAL,Handler) as srv:
        thread=threading.Thread(target=srv.serve_forever,kwargs=dict(poll_interval=.04),daemon=True)
        thread.start()
        try:yield
        finally:
            srv.shutdown()
            thread.join(timeout=5)
            need(not thread.is_alive(),'listener still active')
def fetch(verb,path,expected,body=None,mime='application/json',origin=ORIGIN):
    conn=http.client.HTTPConnection(*LOCAL,timeout=180)
    try:
        if body is not None and not isinstance(body,bytes):body=js(body)
        conn.request(verb,path,body,{'Host':'127.0.0.1:8765','Origin':origin,'Content-Type':mime})
        response=conn.getresponse()
        data=response.read(24_000_001)
        need(response.status==expected,'wrong HTTP status '+str(response.status))
        headers={k.lower():v for k,v in response.getheaders() if k.lower() not in ('date','server')}
        need(len(data)<=24_000_000 and int(headers['content-length'])==len(data),'HTTP length')
        need(headers['cache-control']=='no-store' and headers['x-content-type-options']=='nosniff' and
             headers['referrer-policy']=='no-referrer' and "connect-src 'self'" in headers['content-security-policy'],'HTTP headers')
        typ='text/html' if path=='/' and expected==200 else 'application/json'
        need(headers['content-type']==typ+'; charset=utf-8','HTTP type')
        if expected>=400:need(strict(data).get('error'),'error detail')
        return data,dict(status=expected,headers=headers,body_sha=H(data))
    finally:conn.close()
def cli_py(args):
    from spanver import cli
    so,se=io.StringIO(),io.StringIO()
    with redirect_stdout(so),redirect_stderr(se):
        try:rc=cli.main(args)
        except SystemExit as e:rc=int(e.code)
    return so.getvalue().encode(),se.getvalue().encode(),dict(exit=rc,timeout=False,in_process=True)
def enter(root,allow_listener):
    pkg=clean(root/'package',HERE,True)
    base=Path(sys.base_prefix).resolve()
    need('spanver' not in sys.modules,'unexpected import')
    def guard(event,args):
        if event.startswith(('subprocess.','os.spawn','os.exec','webbrowser.')) or event in ('os.system','os.startfile','os.posix_spawn'):
            raise PermissionError('product subprocess blocked')
        if event.startswith('socket.'):
            if not allow_listener and event in ('socket.connect','socket.bind','socket.sendto'):raise PermissionError('network disabled')
            net_guard(event,args)
        if event=='open' and not isinstance(args[0],int):
            value=os.fsdecode(args[0])
            if value.casefold()==os.devnull.casefold():return
            path=Path(value).resolve()
            writing=args[2]&(os.O_WRONLY|os.O_RDWR|os.O_APPEND|os.O_CREAT|os.O_TRUNC)
            if path.is_relative_to(root):
                if (path.is_relative_to(pkg) and writing) or BAD.search(path.as_posix()):raise PermissionError('unapproved package operation')
            elif writing or not (path.is_relative_to(base) or path.parent==HERE):
                raise PermissionError('file outside private run')
    sys.addaudithook(guard)
    sys.path.insert(0,str(pkg))
    import spanver
    need(Path(spanver.__file__).resolve()==pkg/'spanver/__init__.py','staged import')
