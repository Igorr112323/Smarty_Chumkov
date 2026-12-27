"""Cross-check local build receipts and recorded cold-environment smoke tests."""
from pathlib import Path
import sys,datetime,json,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from proofkit63 import csvbytes,read,filehash
from cleanbuild63 import sha,wire,wheels,D,A,ENV,HOST,NUPKG,APP,TOOLS
from zipbuild63 import ARCHIVES
T=datetime.datetime.fromisoformat
INITIAL='c0f66c3d17fd0e5cefc6b907e3d180681ec9ae478dab9574f9a2e8fd5998b78c'
COLD='b85dd91d524fd903c8451f7bda8d5060362745f4ea8b8a6c042bb89d0e88c1af'
PROGRAM='c96f78cdf8d414ce9ccb51de4d9fffce7b1a4c2e091782bf4d89d4bffac23961'
PLAN='7439aad24e6570e71a843ca4d1b099bed9a94bc00d18645f34c0469571ed6aba'
SHELL='15b7e286bfe9a11303fb92be62802c91253971e2745b03b5de95c0624f6307d2'
FIELDS='0ea343bf5b52ff059f6d1317ca1a37d375d050fa6d6c929b8c4ab7fab80b7166'
def same_receipt(first,h):
    drop=lambda s:{k:v for k,v in s.items() if k not in ('log','utc')}
    assert drop(h)==drop(first) and h['sha256']==APP['spanver.exe'] and h['builder']==TOOLS['nativebuild63.py']
def verify(base,ev,src,site,root,local=False):
    assert filehash(site/'plan.md')==PLAN
    assert filehash(src/'code/cleanbuild63.py')==PROGRAM
    if not local:assert filehash(base/'tools/cleanbuild63.py')==PROGRAM
    assert filehash(base/'CheckOpen.ps1')==SHELL
    for n,h in TOOLS.items():assert filehash(base/'tools'/n)==h
    assert filehash(root/'start.json')==INITIAL and filehash(root/'complete.json')==COLD
    start=read(root/'start.json');final=read(root/'complete.json')
    assert final['started']==INITIAL and start['program']==PROGRAM
    assert start['inputs']==ENV==filehash(ev/'audit/environmentF.json')
    meta=read(ev/'audit/environmentF.json')
    assert start['tools']==TOOLS and start['host']==meta['python312_exe']==HOST
    assert start['baseline']==APP and start['smoke']==sha(wire([D,A]))
    assert start['source']=={k:list(v) for k,v in ARCHIVES.items()}
    assert start['modes']==['full','reduced'] and set(final['receipts'])==set(start['modes'])
    assert filehash(base/'measured/Q-18651.zip')==APP['Q-18651.zip']
    assert filehash(base/'runtime/spanver-0.4.0.zip')==APP['spanver-0.4.0.zip']
    assert filehash(base/'runtime/spanver-0.4.0.exe')==APP['spanver.exe']
    pack=ev/'packaging/zip.json';win=read(ev/'packaging/exe.json')
    assert start['zlib']==read(pack)['zlib']
    prior=T(start['utc'])
    rows=[]
    for label,dirname,size in [('full','all',3284),('reduced','Сборка 7',2783)]:
        area=root/(dirname if local else label)
        before=read(area/'start.json')
        assert before['start']==INITIAL and before['mode']==label
        assert final['receipts'][label]==filehash(area/'complete.json')
        after=read(area/'complete.json')
        assert after['started']==filehash(area/'start.json')
        assert after['mode']==label and after['setup']==filehash(area/'environment.json')
        config=read(area/'environment.json')
        assert config['items']==size and config['interpreter']==meta['python310_exe']
        assert config['archives']=={'python.3.10.11.nupkg':NUPKG,**{'py310wheels/'+n:h for n,h in wheels(meta,label).items()}}
        assert after['packages']==filehash(pack)==filehash(area/'packs/proof.json')
        assert after['exe']==filehash(area/'platform/receipt.json')
        native=read(area/'platform/receipt.json')
        same_receipt(win,native)
        assert prior<=T(before['utc'])<=T(native['utc'])<=T(after['utc'])<=T(final['utc'])
        prior=T(after['utc'])
        assert after['versions']==native['versions']
        assert after['outputs']==APP and set(after['responses'])==set(APP)
        for name,x in after['responses'].items():
            assert sha(wire(x))==after['output_sha256']==FIELDS
            assert x['meta']['answer_len']==len(A) and x['meta']['doc_len']==len(D) and 'elapsed_ms' not in x['meta']
            assert x['meta']['backend']=='compact' and x['meta']['method']=='Q-18651'
            assert all(0<=s['start']<=s['end']<len(A) and 0<=s['risk']<=1 and 0<=s['confidence']<=1 for s in x['spans'])
            if local:
                item=area/('packs/'+name if name.endswith('.zip') else 'platform/dist/spanver.exe')
                assert filehash(item)==APP[name]
            rows.append(dict(profile=label,package=name,wheels=len(config['archives'])-1,files=config['items'],
                             python=native['versions'][0],pyinstaller=native['versions'][1],
                             hash_tree=config['setup'],package_sha256=APP[name],same=True,
                             spans=len(x['spans']),compact_fields_sha256=FIELDS))
    return {'build-clean.csv':rows}
def shell(base,ev,src,home):
    assert filehash(base/'context.ps1')=='4afc048c7b796063767ffe30e5f5b6ce8b42a42fb9c00821ff6a0d09dfb3abe3'
    assert filehash(home/'packs.json')==filehash(ev/'packaging/zip.json')
    same_receipt(read(ev/'packaging/exe.json'),read(home/'platform.json'))
    ps=(base/'CheckOpen.ps1').read_text('utf8')
    seq=ps.split("$steps63='",1)[1].split("'.Split",1)[0].split()
    st=(src/'code/stepsaudit63.py').read_text('utf8')
    assert seq==st.split("STEPS='",1)[1].split("'.split",1)[0].split()
    for name in ['refit63','reissue63','stepsaudit63','liveaudit63','pathfit63','pathfull63','inputs63','pairrun63']:
        assert filehash(src/'code'/(name+'.py')) in ps
    for label,task in [('steps','Steps'),('build','Build'),('count','Recount')]:
        transcript=(home/(label+'.txt')).read_text('utf8')
        assert f'Completed {task}. No new acceptance decision.' in transcript
        if label=='steps':
            assert transcript.count('SKIP FINISHED ')==37 and 'No new model calls.' in transcript
            assert filehash(ev/'replay/rebuilt/complete.json') in transcript
        if label=='count':
            for split in ('events','folds'):
                h=read(ev/'audit'/('check-'+split+'.json'))
                assert str(h['public_pair_evaluations'])+' observations in '+str(h['response_groups'])+' groups' in transcript
        if label=='build':
            assert all(h in transcript for h in APP.values())
def prove(base,ev,src):
    folder=ev/'clean'
    tab=verify(base,ev,src,folder,folder)
    shell(base,ev,src,folder/'shell')
    return tab
def publish(cmd):
    from collect63 import w,k,ev,copy,put
    site=w/'publication/clean';root=w.parent/'clean63-01';out=ev/'clean'
    data=verify(k,ev,w,site,root,True)
    print('Matched both builds, files and smoke tests',len(data['build-clean.csv']))
    if cmd=='install':
        copy(site/'plan.md',out/'plan.md')
        for name in ['start.json','complete.json']:copy(root/name,out/name)
        for label,folder in [('full','all'),('reduced','Сборка 7')]:
            for name in ['start.json','complete.json','environment.json','packs/proof.json','platform/receipt.json']:
                copy(root/folder/name,out/label/name)
        for label in ['build','steps','count']:
            copy(w/('logs-script'+label+'63-01.txt'),out/'shell'/(label+'.txt'))
        copy(w.parent/'source63-proof01/proof.json',out/'shell/packs.json')
        copy(w.parent/'rebuild63-proof01/receipt.json',out/'shell/platform.json')
        for n in ['cleanbuild63.py',Path(__file__).name]:copy(w/'code'/n,k/'tools'/n)
        assert prove(k,ev,w)==data
        for name,rows in data.items():put(k/'tables'/name,csvbytes(rows))
        print('Installed',filehash(out/'complete.json'))
if __name__=='__main__':
    assert __debug__ and sys.argv[1:] in (['audit'],['install'])
    publish(sys.argv[1])
