"""Read synthetic intermediate values from the registered V2 helpers. No verify calls."""
from pathlib import Path
import sys,hashlib,zlib,base64,json
def checked(p,expected):
    raw=Path(p).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError(p)
    return raw
def receipt(v):
    return json.loads(checked('checks-v2-'+v+'.json',{
        '310':'7a24f7a046125ac0d22960165ac2165c53f62eb8843ecf799ce49672e8e541a8',
        '312':'2f132de5b09fef1a7f49af65801cf826b2b71940b804b5395296c854a42f3e01'}[v]))
def validate(data,r):
    for key,items in data.items():
        expected=r['additional']['advanced'][key]
        if set(items)!=set(expected):raise ValueError('key')
        for name,obj in items.items():
            raw=json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True).encode()
            if hashlib.sha256(raw).hexdigest()!=expected[name]:raise ValueError('unexpected '+key+' '+name)
def collect(c,src,root):
    c.g.isolate(root,src)
    from spanver import evidence34 as ev,feat65 as ft,support_windows as sw,compact_claims as cc
    data={'shapes':{},'compact':{}}
    for k in ('near','memo-word','memo-vary','notice','unicode','ordered'):
        a,d=c.PAIRS[k]
        sm={(0,len(a)-1):.28}
        with ft.alignment_scope(a,d):
            data['shapes'][k]=ev.shape(a,d),ev.shape(a,d,sm)
        toy={'whole':{'base':[0.,.1,.25],'rounds':[]},'part':{'base':[.2,.11],'rounds':[]},
             'cut':.46,'part_cut':.39}
        data['compact'][k]=sw.features(a,d),cc.encode(a,d),cc.compact(a,d,toy)
    c.g.clear_app()
    sys.path.remove(str(root))
    return data
def make():
    checked('check3v2.py','be4195a7f8dfbf3ac8bf59140e73bc6ac20a266856989abd476394c22d4b6a7e')
    sys.path.insert(0,str(Path.cwd()))
    import check3v2 as c
    r=receipt('310' if sys.version_info.minor==10 else '312')
    old=collect(c,c.files,c.g.PREV)
    new=collect(c,c.out,c.ROOT)
    c.g.need(c.g.js(old)==c.g.js(new),'full same-process parity')
    validate({'shapes':new['shapes']},r)
    print(base64.b64encode(zlib.compress(c.g.js(new))).decode())
def compare():
    rows=[json.loads(zlib.decompress(base64.b64decode(line.strip(),validate=True))) for line in sys.stdin if line.strip()]
    if len(rows)!=2:raise ValueError('two inputs')
    a,b=rows
    a0,b0=receipt('310'),receipt('312')
    validate({'shapes':a['shapes']},a0)
    validate({'shapes':b['shapes']},b0)
    if a0['outputs']!=b0['outputs']:raise ValueError('public outputs')
    def gaps(x,y):
        if type(x)!=type(y):raise ValueError('type')
        if type(x)==dict:
            if x.keys()!=y.keys():raise ValueError('mapping keys')
            for k in x:yield from gaps(x[k],y[k])
        elif type(x)==list:
            if len(x)!=len(y):raise ValueError('length')
            for i,j in zip(x,y):yield from gaps(i,j)
        elif type(x) in (int,float):yield abs(x-y)
        elif x!=y:raise ValueError('metadata')
    def stats(left,right):
        d=list(gaps(left,right))
        return dict(numeric=len(d),max_abs=max(d),changed=sum(z>0 for z in d),
             cases=len(left),different_cases=sum(left[k]!=right[k] for k in left))
    out={'shape_signed_both':stats(a['shapes'],b['shapes'])}
    for i,key in enumerate(('support_features','claim_encode','claim_compact')):
        out[key+'_fresh']=stats({k:v[i] for k,v in a['compact'].items()},{k:v[i] for k,v in b['compact'].items()})
    prior={}
    for who,row,r in (('310',a,a0),('312',b,b0)):
        prior[who]=[]
        for k,v in row['compact'].items():
            try:validate({'compact':{k:v}},{'additional':{'advanced':{'compact':{k:r['additional']['advanced']['compact'][k]}}}})
            except ValueError:prior[who].append(k)
    report={'same_process_L2_V2':True,'structure_equal':True,'public':len(a0['outputs']),
            'prior_compact_sha_not_repeated':prior,'differences':out,'timing':False}
    print(json.dumps(report,allow_nan=False,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
    if sys.argv[1:]==['--make']:make()
    elif sys.argv[1:]==['--compare']:compare()
    else:raise ValueError('mode')
