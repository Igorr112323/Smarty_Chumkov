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
def make():
    checked('check3v2.py','be4195a7f8dfbf3ac8bf59140e73bc6ac20a266856989abd476394c22d4b6a7e')
    sys.path.insert(0,str(Path.cwd()))
    import check3v2 as c
    r=receipt('310' if sys.version_info.minor==10 else '312')
    c.g.isolate(c.ROOT,c.out)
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
    validate(data,r)
    print(base64.b64encode(zlib.compress(c.g.js(data))).decode())
def compare():
    rows=[json.loads(zlib.decompress(base64.b64decode(line.strip(),validate=True))) for line in sys.stdin if line.strip()]
    if len(rows)!=2:raise ValueError('two inputs')
    a,b=rows
    a0,b0=receipt('310'),receipt('312')
    validate(a,a0);validate(b,b0)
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
    results={}
    for key in ('shapes','compact'):
        left,right=a[key],b[key]
        d=list(gaps(left,right))
        results[key]={'numeric':len(d),'max_abs':max(d),'changed':sum(z>0 for z in d),
            'cases':len(left),'different_cases':sum(left[k]!=right[k] for k in left)}
    print(json.dumps({'structure_equal':True,'public':len(a0['outputs']),'matched_original_sha':True,
                      'auxiliary':results},allow_nan=False,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
    if sys.argv[1:]==['--make']:make()
    elif sys.argv[1:]==['--compare']:compare()
    else:raise ValueError('mode')
