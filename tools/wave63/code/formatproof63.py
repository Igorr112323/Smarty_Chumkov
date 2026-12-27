"""Recompute agreement and Unicode projection for the archived synthetic TTY, HTTP and browser observations."""
import sys,json,zlib,collections,datetime
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import read,filehash,digest,csvbytes
CLI_REG='4c2a9d593b8f9338e8787d60424375242a0e17abe682f2bc4a5e1948c7b499dc'
BROW_REG='d63415db41c1d4cee48a17058214a915e4927499a12914efaed01aff16d8a691'
TARGETS=('exe','zip310','zip312')
T=datetime.datetime.fromisoformat
def unpack(p):return json.loads(zlib.decompress(p.read_bytes()))
def groups(rows):
    yield 'total','all',list(range(len(rows)))
    for col in ('group','form'):
        for val in sorted(set(x[col] for x in rows)):
            yield col,val,[i for i,r in enumerate(rows) if r[col]==val]
def changed(before,after,ref,indices):
    def yes(i,pattern):
        if 'meta' not in after[i]:return False
        return pattern(after[i])==pattern(before[i])
    changes=collections.Counter()
    for j in indices:
        changes['missing_fields']+=int('meta' not in after[j])
        changes['schema_rejected']+=int(not ref[j]['schema'])
        changes['different']+=int(digest(before[j])!=digest(after[j]))
        for key,fn in (
             ('coordinates',lambda r:[(v['start'],v['end']) for v in r['spans']]),
             ('types',lambda r:[v['type'] for v in r['spans']]),
             ('scores',lambda r:[[v['risk'],v['confidence']] for v in r['spans']]),
             ('risk',lambda r:r['answer_risk']),('share',lambda r:r['ai_share']),
             ('features',lambda r:r['meta']['token_feature_means']),
             ('tokens',lambda r:r['meta']['tokens'])):
            changes[key]+=int(not yes(j,fn))
    return dict(changes)
def inputset(ev,src,base,site):
    sys.path.insert(1,str(src/'code'))
    import pairgen63 as pg
    sys.path.pop(1)
    h=filehash(site/'registration.json')
    reg=read(site/'registration.json')
    assert h==CLI_REG and reg['plan']==filehash(site/'plan.md')
    assert reg['code']==filehash(src/'code'/reg['script'])
    assert reg['binary']==filehash(base/'runtime/spanver-0.4.0.exe')
    assert reg['portable']==filehash(base/'runtime/spanver-0.4.0.zip')
    assert reg['previous']==filehash(ev/'contrasts/registration.json')
    assert reg['data']==filehash(ev/'contrasts/artificial.z')
    for k,u in reg['files'].items():assert filehash(src/'code'/k)==u
    assert not (reg['ranking'] or reg['timing'] or reg['restricted_calls'])
    env=read(ev/'audit/environmentF.json')
    assert reg['py310']==env['python310_exe'] and reg['py312']==env['python312_exe']
    assert filehash(site/'browser.json')==BROW_REG
    br=read(site/'browser.json')
    assert br['registration']==h and br['widths']==[390,1440] and br['pairs']==1536
    assert br['code']==filehash(src/'code'/br['script']) and br['js']==filehash(src/'code/formatpage63.cjs')
    old=read(ev/'function/operations/browser/start.json')
    for n in ('pw','node','browser'):assert old[n]==br[n]
    data=pg.cases()
    assert pg.audit(data)==read(ev/'contrasts/registration.json')['sample']
    assert digest(data)==reg['sample']
    before=unpack(ev/'contrasts/artificial.z')['E2']
    assert len(before)==1536 and digest(before)==reg['reference']
    return reg,br,data,before
def program(root,part,rows,before,reg,local):
    path=root/part
    fp=path/'start.json'
    run=read(fp)
    assert run['code']==reg['code'] and run['part']==part and run['registration']==CLI_REG
    assert T(reg['utc'])<T(run['utc'])
    end=read(path/'complete.json')
    assert end['start']==filehash(fp) and end['originals']==4608 and end['real_inputs']==0
    assert end['normalized']==(192 if part=='http' else 0)
    order=TARGETS+(('lf',) if part=='http' else ())
    assert sorted(end['reports'])==sorted(order)
    reports=[]
    cases=None
    for tag in order:
        task=path/tag
        final=task/'complete.json'
        assert end['reports'][tag]==filehash(final)
        s=read(task/'start.json')
        z=read(final)
        assert z['start']==filehash(task/'start.json') and s['receipt']==end['start']
        assert s['mode']==('zip310' if tag=='lf' else tag) and s['task']==('lf' if tag=='lf' else part)
        assert T(run['utc'])<=T(s['utc'])<=T(z['utc'])<=T(end['utc'])
        assert z['delta']==filehash(task/'differences.z')
        delta=unpack(task/'differences.z')
        if tag=='lf':
            chosen=[i for i,r in enumerate(rows) if r['form']=='unicode']
            assert z['kind']=='full' and len(delta)==192 and all(r['schema'] for r in delta)
            obs=delta
            cases=[(x,rec) for x,rec in zip(chosen,obs,strict=True)]
        else:
            chosen=list(range(len(rows)))
            assert z['kind']=='delta' and len(delta)==z['vs_original']
            update=dict(delta)
            assert len(update)==len(delta) and set(update)<=set(chosen)
            obs=[update.get(i,dict(schema=True,output=before[i])) for i in chosen]
        assert len(chosen)==s['n']==z['n']==len(obs) and digest(chosen)==s['indices']
        assert z['schema']==sum(x['schema'] for x in obs)
        assert z['records']==digest(obs)
        assert z['before']==digest([before[i] for i in chosen])
        actual=[x['output'] for x in obs]
        assert z['after']==digest(actual)
        if local:
            for i,r in zip(chosen,obs,strict=True):
                raw=unpack(task/'responses'/(str(i).zfill(4)+'.z'))
                assert digest(r)==digest(raw)
        if tag=='lf':continue
        for axis,cluster,ii in groups(rows):
            d=changed(before,actual,obs,ii)
            reports.append(dict(interface=part,target=tag,grouping=axis,group=cluster,n=len(ii),**d,
                predicted=digest([before[i] for i in ii]),measured=digest([actual[i] for i in ii])))
            if axis=='total':assert d['different']+sum(not v['schema'] and digest(v['output'])==digest(u) for v,u in zip(obs,before,strict=True))==z['vs_original']
    return reports,cases
def normalize(text):return text.replace('\r\n','\n').replace('\r','\n')
def crlf(rows,before,cases):
    normalized=before[:]
    selected=[]
    states=[]
    for i,entry in cases:
        r=entry['output'];old=before[i]
        normalized[i]=r
        s=rows[i]['model_output'];lf=normalize(s)
        assert len(s)==old['meta']['answer_len'] and len(lf)==r['meta']['answer_len']
        assert len(s)-len(lf)==s.count('\r\n')==2
        mapping=[]
        for j,ch in enumerate(s):
            if ch=='\n' and j!=0 and s[j-1]=='\r':mapping[-1][1]=j
            else:mapping.append([j,j])
        assert len(mapping)==len(lf)
        coords=lambda out:[(z['start'],z['end']) for z in out['spans']]
        raw=coords(old);now=coords(r)
        ext=[(mapping[a][0],mapping[b][1]) for a,b in now]
        assert all(normalize(s[l:t+1])==lf[a:b+1] for (l,t),(a,b) in zip(ext,now,strict=True))
        flags=changed(before,normalized,{i:entry},[i])
        flags.update(spans_before=len(raw),spans_after=len(now),projected_coordinates=int(ext!=raw),
             text=int([normalize(s[l:b+1]) for l,b in raw]!=[lf[l:b+1] for l,b in now]),
             length=int(len(s)!=len(lf)),character_difference=len(s)-len(lf))
        selected.append(rows[i]);states.append(flags)
    result=[]
    for group,tag,ii in groups(selected):
        if group=='form':continue
        result.append(dict(group=tag,n=len(ii),**{key:sum(states[j][key] for j in ii) for key in states[0]}))
    return result,normalized
def displays(base,br,rows,control):
    path=base/'browser'
    begin=path/'start.json'
    header=read(begin)
    assert header['registration']==BROW_REG
    assert header['http']==filehash(base/'http/complete.json')
    assert header['lf']==filehash(base/'http/lf/differences.z')
    assert header['control']==digest(control)
    pin=read(path/'complete.json')
    assert pin['start']==filehash(begin) and pin['real_inputs']==0
    assert T(br['utc'])<T(header['utc'])<T(pin['utc'])
    output=[]
    for width in br['widths']:
        stage=path/str(width)
        link=read(stage/'complete.json')
        assert filehash(stage/'complete.json')==pin['reports'][str(width)]
        assert link['start']==pin['start'] and link['expected']==1536 and link['width']==width
        assert T(header['utc'])<T(link['utc'])<=T(pin['utc'])
        feedback={};issues=0;versions=set()
        for topic,h in link['groups'].items():
            p=stage/'responses'/(topic+'.z')
            assert filehash(p)==h
            block=unpack(p)
            versions.add((block['browser'],block['pw']))
            assert block['outside']==0 and block['posts']==len(block['feedback'])==192 and block['width']==width
            issues+=block['errors']
            for entry in block['feedback']:
                i=entry['i']
                assert i not in feedback and rows[i]['group']==topic
                feedback[i]=entry
                if entry['code']==200:
                    assert entry['width']==width
                    assert entry['same']==(entry['fields']==digest(control[i]))
                    if not entry['same']:assert digest(entry['received'])==entry['fields']
        assert set(feedback)==set(range(1536)) and len(versions)==1
        ver,pw=next(iter(versions))
        for level,form,ii in groups(rows):
            c=[feedback[i] for i in ii]
            checks=('sameInput','ok','same','whole','marks','rows','facts','note','author')
            fields={flag:sum(q.get(flag,False) for q in c) for flag in checks}
            codes=[q['code'] for q in c]
            output.append(dict(target='exe',browser=ver,playwright=pw,width=width,grouping=level,group=form,n=len(ii),
                status_200=codes.count(200),**fields,overflow=sum(q.get('overflow',0)>0 for q in c),
                max_overflow=max(q.get('overflow',0) for q in c),group_errors=sum(q['errors'] for q in c),
                page_errors=issues if level=='total' else '',blocked_external=0,
                fields_expected=digest([digest(control[i]) for i in ii]),
                fields_actual=digest([q.get('fields') for q in c])))
    return output
def report(base,ev,src,site,root,local=False,parts=None):
    reg,br,rows,before=inputset(ev,src,base,site)
    received,lf=program(root,'http',rows,before,reg,local)
    table,control=crlf(rows,before,lf)
    if parts in (None,'browser'):screens=displays(root,br,rows,control)
    else:screens=[]
    if parts is None:
        cli,_=program(root,'cli',rows,before,reg,local)
        received+=cli
        assert len(received)==102 and len(table)==9 and len(screens)==34
    return {'formats.csv':received,'formats-crlf.csv':table,'formats-browser.csv':screens}
def prove(base,ev,src):
    return report(base,ev,src,ev/'formats',ev/'formats')
def publish(cmd):
    from collect63 import k,ev,w,copy,put
    site=w/'publication/interfaces'
    root=w.parent/'formats63-01'
    tables=report(k,ev,w,site,root,True,cmd if cmd in ('http','browser') else None)
    print('Interfaces',[(v['interface'],v['target'],v['n'],v['different']) for v in tables['formats.csv'] if v['grouping']=='total'])
    print('Projection',tables['formats-crlf.csv'][0])
    for z in tables['formats-browser.csv']:
        if z['grouping']=='total':print('Display',z['width'],z['n'],z['same'],z['rows'],z['overflow'],z['page_errors'])
    if cmd not in ('install','anchors'):return
    target=ev/'formats'
    def take(src,name):
        out=src/name
        assert out.suffix in ('.md','.json','.z') and '..' not in out.parts
        copy(out,target/name)
    for n in ['plan.md','registration.json','browser.json']:take(site,n)
    for part in ('http','browser','cli'):
        take(root,part+'/start.json');take(root,part+'/complete.json')
        for code in read(root/part/'complete.json')['reports']:
            sub=part+'/'+code+'/'
            take(root,sub+'complete.json')
            if part=='browser':
                for topic in read(root/sub/'complete.json')['groups']:
                    take(root,sub+'responses/'+topic+'.z')
            else:
                take(root,sub+'start.json');take(root,sub+'differences.z')
    assert prove(k,ev,w)==tables
    if cmd=='install':
        for name,rows in tables.items():put(k/'tables'/name,csvbytes(rows))
        copy(Path(__file__),k/'tools'/Path(__file__).name)
        print('Published',[(x,len(y)) for x,y in tables.items()])
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2 and sys.argv[1] in ('http','browser','audit','anchors','install')
    publish(sys.argv[1])
