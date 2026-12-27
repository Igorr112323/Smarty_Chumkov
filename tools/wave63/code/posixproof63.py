"""Check offline Linux receipts for the two native tests, both ZIPs and the distinct token audit."""
import json,sys,collections,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import sha,read,filehash,ensure,listed,sat,csvbytes
LAB='0072b94417c778338c50aab7595d6571db6bb9b6ae86d4cb97b6024071e84b5d'
INDEX='cb731b892613c1b560c578aa68f18185c316b2290a463c13880136674467500c'
QEMU='c685be563d0e139596a8aa9ddb6be7236e205ab104b89a69a7798d1b319d11bc'
POSIX='4a54c62a2366c78960d5e7fc0d22247fe377c89a3ba471515bba7caae37901a4'
SUCCESS='bda46c75fd3eebfbafac51e1dcaa145ee4695e272d400ac0ad57dde95389ff32'
VECTOR='fc24713813099feaa26db46fac8131d09f19afa7030375a37bdcf383448f1f5e'
RESULT='68734f9f4ab611a10c260277453e957d3b2db7ddd552fc435f0e3067163521f5'
ARGS=['-L','../../qemu-bin/share','-machine','pc','-accel','tcg,thread=single','-cpu','max',
      '-smp','1','-m','3072M','-nodefaults','-no-user-config','-display','none','-monitor','none','-nic','none',
      '-serial','stdio','-no-reboot','-kernel','../kernel','-initrd','session.cpio',
      '-append','console=ttyS0,115200n8 quiet loglevel=3 panic=1 rdinit=/init nowatchdog']
def session(dir,src):
    a=read(dir/'begin.json')
    b=read(dir/'exit.json')
    assert a['args']==ARGS and a['system']==LAB and a['qemu']==QEMU
    assert a['program']==filehash(src/'code/jammy63.py')
    assert b['begin']==filehash(dir/'begin.json') and b['log']==filehash(dir/'console.txt')
    assert b['success'] and b['zero'] and b['rc']==0 and 0<b['seconds']<=a['timeout']
    sat([a['utc'],b['utc']])
    lines=(dir/'console.txt').read_bytes().splitlines()
    assert lines.count(b'LAB_OK')==lines.count(b'LAB_DONE 0')==1
    assert lines.index(b'LAB_LAUNCH')<lines.index(b'LAB_OK')<lines.index(b'LAB_DONE 0')
    return lines
def get_record(lines,prefix):
    record,=[t for t in lines if t.startswith(prefix+b' ')]
    _,digest,body=record.split(b' ',2)
    assert digest.decode()==sha(body)
    return json.loads(body)
def checklab(ev,src):
    where=ev/'lab'
    env=ensure(where/'environment.json',LAB)
    public=ensure(where/'files.json',INDEX)
    assert env['python']=='3.14.11' and env['index']==INDEX
    assert env['script']==filehash(src/'code/jammy63.py')
    assert env['qemu']['qemu-system-x86_64.exe']==QEMU and len(env['qemu'])==122
    assert len(public)==24 and len(env['versions'])==26
    assert sum(x['size'] for x in public)==186667512 and env['num']==3148 and env['bytes']==291722240
    assert all(a['sha256']==env['versions'][a['filename']] for a in public)
    assert {i['name']:i['version'] for i in public if i['kind'] in ('tar','wheel')}=={
        'cpython':'3.11.18','numpy':'1.26.4','scipy':'1.14.1','scikit-learn':'1.5.2'}
    for key,value in read(ev/'parity/pinned_start.json')['wheels'].items():
        if key.endswith('py3-none-any.whl'):assert value==env['versions'][key]
    lines=session(where/'smoke01',src)
    assert b'PACKAGES 1.26.4 1.14.1 1.5.2 1.4.2 3.5.0' in lines
    assert b"VERSIONS 3.11.18 5.15.0-217-generic ('glibc', '2.35') 0" in lines
    libs,=[json.loads(t[5:]) for t in lines if t.startswith(b'BLAS ')]
    assert [t['architecture'] for t in libs if t['internal_api']=='openblas']==['Haswell','Haswell']
    assert len(libs)==3 and all(t['num_threads']==1 for t in libs)
    return env
def posix(ev,src):
    lab=checklab(ev,src)
    path=ev/'posix'
    op=ev/'function/operations'
    reg=ensure(path/'registration.json',POSIX)
    assert reg['plan']==filehash(path/'plan.md') and reg['env']==LAB
    assert reg['smoke']==filehash(ev/'lab/smoke01/exit.json')
    base=ensure(ev/'unit/runtime.json',reg['failed_group'])
    assert base['summary']==dict(tests=77,passed=75,failures=1,skipped=1,errors=0)
    assert base['pytest']==reg['pytest']=='9.2.0'
    assert base['guard']==reg['files']['tests/isolation/unit_data_guard.py']
    assert len(reg['wheels'])==5 and len(reg['files'])==27
    for key,h in reg['scripts'].items():assert filehash(listed(src/'code',key))==h
    summary=ensure(path/'review.json',SUCCESS)
    assert summary['reg']==POSIX and summary['begin']==filehash(path/'begin.json')
    assert summary['exit']==filehash(path/'exit.json')
    inp=ensure(path/'manifest.json',summary['inputs'])
    assert inp['driver']==filehash(src/'code/posix63.py')
    assert inp['roles']==['links','validation','runtime']
    data=inp['contents']
    assert data['entry.py']==filehash(src/'code/posixguest63.py')
    assert data['testprocess.py']==filehash(src/'code/posixtests63.py')
    assert data['portable63.py']==reg['scripts']['portable63.py']
    assert data['registration.json']==POSIX
    for f,h in {**reg['extra'],**reg['files']}.items():assert data['repo/'+f]==h
    for f,h in reg['archives'].items():assert data[f]==h
    taken={'registration.json','entry.py','testprocess.py','portable63.py',*reg['archives']}
    assert all(f in taken or f.startswith(('packages/','repo/')) for f in data)
    lines=session(path,src)
    sat([lab['utc'],read(ev/'lab/smoke01/exit.json')['utc'],reg['utc'],read(path/'begin.json')['utc'],
         read(path/'exit.json')['utc'],summary['utc']])
    records={}
    for name,h in summary['outputs'].items():
        p=ensure(path/(name+'.json'),h)
        assert p==get_record(lines,('OUT_'+name).encode())
        records[name]=p
    heading=records['START']
    assert heading['source']==summary['inputs'] and heading['network_devices']==0
    assert heading['python']=='3.11.18' and heading['distro']==['glibc','2.35'] and heading['roles']==inp['roles']
    links=records['links']
    assert links['started'] and links['rc']==0 and links['err']==sha(b'')
    syms=links['test']
    assert syms['guard'] and syms['native_before'] and syms['exit']==0 and syms['pytest']==reg['pytest']
    assert syms['summary']==summary['results']['links']['result']==dict(tests=2,passed=2,errors=0,failures=0,skipped=0)
    tests=[]
    for case,loc,win in zip(syms['cases'],reg['tests'],['setup failed 1314','skipped 1314'],strict=True):
        name=loc.split('::')[0]
        assert case['name']==loc.split('::')[1] and case['status']=='passed'
        assert case['module']==name[:-3].replace('/','.')
        assert reg['files'][name]==base['tests'][name.split('/')[1]]
        tests.append(dict(node=loc,source=reg['files'][name],Windows_3_12_14=win,Linux_3_11_18=case['status'],
            pytest=reg['pytest'],guard=True,real_symlinks=True,origin='posix/links.json'))
    table=[]
    for name in ('validation','runtime'):
        res=records[name]
        assert res['rc']==summary['results'][name]['rc']==0
        v=res['test']
        x=ensure(op/'portability'/name/'done.json',reg['verification'][name])['versions'][0]
        assert x['python']=='3.10.11' and v['python']==heading['python']
        assert v.keys()==x.keys()
        flags={k:x[k]==v[k] for k in x if k!='python'}
        assert flags==summary['results'][name]['result']
        assert [k for k,status in flags.items() if not status]==['features']
        assert v['synthetic_pairs']==137 and v['calls']==274 and v['tokens']==16347 and v['no_network']
        assert v['invalid_inputs']==23 and v['integrity_negative_tests']==2
        table.append(dict(role=name,bytes_sha=v['zip'],pairs=v['synthetic_pairs'],tokens=v['tokens'],windows=x['python'],
            linux=v['python'],no_network=v['no_network'],negative_integrity=v['integrity_negative_tests'],invalid=v['invalid_inputs'],
            match_full=flags['full'],match_spans=flags['coord'],match_token_bytes=flags['features'],
            full=v['full'],coords=v['coord'],win_tokens=x['features'],linux_tokens=v['features'],reference='posix/'+name+'.json'))
    for key in ('full','coords','win_tokens','linux_tokens'):assert table[0][key]==table[1][key]
    return {'posix-links.csv':tests,'posix-outputs.csv':table,'token-arithmetic.csv':additional(ev,src,summary)}
def additional(ev,src,summary):
    folder=ev/'token-math'
    reg=ensure(folder/'registration.json',VECTOR)
    assert reg['env']==LAB and reg['previous']==SUCCESS
    assert reg['plan']==filehash(folder/'plan.md')
    assert reg['zip']==read(ev/'function/operations/identity.json')['zip']
    for f,h in reg['scripts'].items():assert filehash(listed(src/'code',f))==h
    assert reg['win311']==read(ev/'minors/prepared.json')['versions']['3.11.9']['cli']
    a=folder/'tokenwin01'
    b=folder/'tokenlinux01'
    primary=ensure(a/'summary.json','1a16324c6404511bda531b54baed33453b2ca5492e09b43d221d3310b18da005')
    other=ensure(b/'summary.json',RESULT)
    start=ensure(a/'begin.json',primary['begin'])
    assert other['exit']==filehash(b/'exit.json') and other['begin']==filehash(b/'begin.json')
    manifest=ensure(b/'manifest.json',other['manifest'])
    assert manifest['base']==filehash(a/'summary.json')
    assert start['registration']==manifest['registration']==VECTOR
    assert start['program']==manifest['program']==reg['scripts']['vectorcheck63.py']
    sat([summary['utc'],reg['utc'],start['utc'],primary['utc'],manifest['utc'],read(b/'begin.json')['utc'],
         read(b/'exit.json')['utc'],other['utc']])
    x,y=primary['observation'],other['observation']
    assert y==get_record(session(b,src),b'MATH')
    assert manifest['files']=={'entry.py':reg['scripts']['vectorguest63.py'],'vectortrial63.py':reg['scripts']['vectortrial63.py'],
        'runtime.zip':reg['zip'],'reference.json':x['reference']}
    assert x['system']=='win32' and y['system']=='linux'
    assert x['python']=='3.11.9' and y['python']=='3.11.18'
    for n in ('pairs','inputs','archive','tokens','spans','full','driver','names','reference'):assert x[n]==y[n]
    assert x['driver']==reg['scripts']['vectortrial63.py'] and x['archive']==reg['zip']
    assert x['pairs']==64 and x['tokens']==8068 and x['features']!=y['features']
    assert y['changes']==dict(full=0,spans=0,bounds=0,tokens=13)
    assert len(y['names'])==6 and len(set(y['names']))==6
    rows=[]
    for name,c,d in zip(y['names'],x['numbers'],y['numbers'],strict=True):
        delta=y['columns'][name]
        assert delta['n']==8068 and 0<=delta['values']<=delta['bytes']<=13
        assert (delta['maximum']==0)==(not delta['values']) and (c==d)==(delta['bytes']==0)==(not delta['spacing'])
        rows.append(dict(feature=name,pairs=64,tokens=8068,equal_values=8068-delta['values'],
                  changed_value=delta['values'],changed_bits=delta['bytes'],max_abs=delta['maximum'],max_steps=delta['spacing'],
                  win3119=c,linux31118=d,changed_tokens=13,changed_predictions=0,changed_bounds=0,
                  origin='token-math/tokenlinux01/summary.json'))
    assert sum(q['changed_value'] for q in rows)==15 and max(q['max_steps'] for q in rows)==1
    return rows
def publish():
    from collect63 import w,k,ev,copy,put,forbidden
    lab=w.parents[1]/'resources/linux-matrix/lab01'
    for group in ('posix','token-math'):
        for n in ('registration.json','plan.md'):copy(w/'publication'/group/n,ev/group/n)
    copy(lab.parent/'files.json',ev/'lab/files.json')
    copy(lab/'environment.json',ev/'lab/environment.json')
    basic=['begin.json','exit.json','console.txt']
    mapping=[('smoke01','lab/smoke01',basic),('posix01','posix',basic+['START.json','links.json','validation.json',
         'runtime.json','review.json','manifest.json']),('tokenwin01','token-math/tokenwin01',['begin.json','summary.json']),
         ('tokenlinux01','token-math/tokenlinux01',basic+['manifest.json','summary.json'])]
    for key,dest,names in mapping:
        for name in names:
            f=lab/key/name
            data=f.read_bytes()
            assert not any(token in data for token in forbidden) and b'Users' not in data
            copy(f,ev/dest/name)
    for name,rows in posix(ev,w).items():
        put(k/'tables'/name,csvbytes(rows))
        print(name,len(rows))
    copy(w/'code/posixproof63.py',k/'tools/posixproof63.py')
if __name__=='__main__':
    assert __debug__
    publish()
