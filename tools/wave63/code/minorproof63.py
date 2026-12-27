"""Verify portability and synthetic service transcripts for 6 Windows x64 versions. Only stdlib."""
from pathlib import Path
import sys,os,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import read,filehash,sat,ensure,listed,csvbytes
REG='93cd38b6f610011de63358e5d99d522cc9978bcc1b66b8c507a9c911837fe0dd'
F='e2a0cdcd7e9816a9b290d2c606d6230a6c7c9d6379468d2b57105fce762a287c'
MINORS=('3.11.9','3.13.17','3.14.11','3.15.3')
BASE=('3.10.11','3.12.14')
ZIP=('validation','runtime')
def data_equal(q,w,exclude):
    assert q.keys()==w.keys()
    return {k:q[k]==w[k] for k in q if k not in exclude}
def service(s,t):
    return {k:data_equal(s[k],t[k],('calls','memory')) for k in ('cli','http')}
def windows(ev,src):
    op=ev/'function/operations'
    path=ev/'minors'
    reg=ensure(path/'registration.json',REG)
    assert reg['configuration']==filehash(ev/'frozen.json') and reg['plan']==filehash(path/'plan.md')
    assert reg['operations']==filehash(src/'plans/operations/plan.md')
    for n,h in reg['scripts'].items():assert filehash(listed(src/'code',n))==h
    for n,h in reg['published'].items():assert filehash(listed(op,n))==h
    manifest=ensure(path/'complete.json',F)
    assert manifest['data']=='synthetic' and not manifest['quality_evaluation'] and manifest['version']=='0.4.0'
    assert list(manifest['results'])==list(MINORS)
    setup=ensure(path/'prepared.json',manifest['prepared'])
    assert setup['script']==manifest['script']==filehash(src/'code/minors63.py') and setup['registration']==REG
    sat([read(ev/'frozen.json')['utc'],reg['utc'],setup['utc'],manifest['utc']])
    main=read(op/'identity.json')
    archives=dict(validation=main['original'],runtime=main['zip'])
    tests=collections.defaultdict(dict)
    services={}
    for j in ZIP:
        controls=read(op/'portability'/j/'done.json')['versions']
        for n,x in zip(BASE,controls,strict=True):
            assert x['python']==n
            tests[n][j]=x
    for n,name in zip(BASE,('zip310','zip312')):
        services[n]=read(op/'service'/(name+'.json'))
    reference=services[BASE[0]]
    exe={}
    assert [x['python'] for x in reg['archive']]==list(MINORS)
    for item in reg['archive']:
        n=item['python']
        where=path/n
        a=ensure(path/('catalog-'+n+'.json'),item['catalog'])
        assert a['authors']=='Python Software Foundation' and a['size']==item['size']
        assert a['archive']==f'https://api.nuget.org/v3-flatcontainer/python/{n}/python.{n}.nupkg'
        assert a['sha512']==item['sha512'] and a['version']==n
        s=setup['versions'][n]
        assert s['archive']==item['sha256'] and s['output']==n+' 64 1 1 True'
        runtime=ensure(where/'runtime-files.json',s['checksums'])
        assert s['files']==len(runtime) and s['cli']==runtime['tools/python.exe']
        exe[n]=s['cli']
        assert all(f.startswith('tools/') and len(h)==64 for f,h in runtime.items())
        prev=setup['utc']
        for name in (*ZIP,'service'):
            out=ensure(where/(name+'.json'),manifest['results'][n][name])
            begin=ensure(where/(name+'-begin.json'),out['began'])
            sat([prev,begin['utc'],out['utc'],manifest['utc']])
            prev=out['utc']
            assert begin['registration']==REG and begin['exe']==s['cli'] and begin['python']==n
            assert begin['driver']==manifest['script'] and begin['mode']==name and out['success']
            assert begin['zip']==archives.get(name,main['zip'])
            if name=='service':
                services[n]=out['results']
                assert service(services[n],reference)==out['equal']
            else:
                tests[n][name]=out['test']
                assert data_equal(out['test'],tests[BASE[0]][name],('python',))==out['equal']
    rows=[]
    for n in sorted(tests):
        a=services[n]
        assert all(all(x.values()) for x in service(a,reference).values())
        cli,http=a['cli'],a['http']
        assert len(cli['calls'])==http['mixed_parallel_calls']==12 and http['threads']==4 and http['port']==8765
        assert http['response']==cli['full_response'] and http['boundary']==cli['boundary']
        assert cli['max_chars']==2000000 and len(cli['too_long_rejected'])==2
        for j in ZIP:
            x=tests[n][j]
            assert x['python']==n and x['zip']==archives[j]
            assert x['launcher']==reg['scripts']['portable63.py']
            assert x['no_network'] and x['no_site'] and x['name']=='Q-18651'
            assert all(data_equal(x,tests[BASE[0]][j],('python',)).values())
            assert (x['synthetic_pairs'],x['calls'],x['tokens'],x['invalid_inputs'],x['integrity_negative_tests'])==(137,274,16347,23,2)
            for field in ('coord','full','features','calibration','model'):
                assert x[field]==tests[BASE[0]]['validation'][field]
            full=j=='runtime'
            rows.append(dict(version=n,build=j,zip=x['zip'],test_pairs=x['synthetic_pairs'],calls=x['calls'],
                 tokens=x['tokens'],rejected_inputs=x['invalid_inputs'],integrity_rejections=x['integrity_negative_tests'],
                 model=x['model'],all_output_except_time=x['full'],coordinates=x['coord'],token_features=x['features'],
                 equal_to_310=True,cli=len(cli['calls']) if full else '',parallel_requests=http['mixed_parallel_calls'] if full else '',
                 api_threads=http['threads'] if full else '',api_output=http['response'] if full else '',
                 evidence='minors/'+n if n in MINORS else 'function/operations',extra_interpreter_sha256=exe.get(n,'')))
    assert len(rows)==12
    return rows
if __name__=='__main__':
    from collect63 import w,k,ev,copy,put,forbidden
    assert __debug__
    orig=w.parent/'minors63-01'
    dest=ev/'minors'
    paths=[(w/'publication/minors',v) for v in ['plan.md','registration.json']]
    paths.extend((orig,v) for v in ['prepared.json','complete.json'])
    for n in MINORS:
        paths.append((w.parents[1]/'resources/minor-python','catalog-'+n+'.json'))
        for name in ['runtime-files']+[j+x for j in (*ZIP,'service') for x in ('','-begin')]:
            paths.append((orig,n+'/'+name+'.json'))
    for d,a in paths:
        contents=(d/a).read_bytes()
        assert not any(p in contents for p in forbidden) and b'Users' not in contents
    for d,a in paths:copy(d/a,dest/a)
    rows=windows(ev,w)
    put(k/'tables/interpreters.csv',csvbytes(rows))
    copy(w/'code/minorproof63.py',k/'tools/minorproof63.py')
    print('Windows versions',len(rows)//2,'ZIP tests',len(rows),F)
