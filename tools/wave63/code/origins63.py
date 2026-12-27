"""Verify import and all pre-existing changes against explicit, previously frozen F: backup manifests."""
from pathlib import Path
import hashlib,sys,json,os,subprocess,datetime,shutil,collections
KEYS={
'changes':'40ff2343e77217f27ad14689ca6e73aef5a31c633210dab8a8f274c1965ff08b',
'legacy-changes':'7492416b47b84edff6335fa366982f06348eddc81eeea31f2a54abced1d297c5',
'source':'8997595ef7118908a25b1dbbd2b807995cf10c2a278e4a29efc9e51ff31ca7d7',
'project':'6da6d2d7b05c3c061f91fc97467c35d6bfff943035751e9e40c1b7b2894b74d7',
'resources':'be7d645f197b5a14d9b53b11ca9580a94e6acc84fa6049e49d76ad43c308d8e4',
'open63':'cb3825cf857b5831d30443abe43c1e4166d509fb9320ce906efd2c306b689f41',
'previous-open':'d2b767d8b5db32553c9a77bd14bc5f408d992f7d27eb5115dfd95a32c2a60a7a',
'training62':'f34d4c9903716357015327db2f715ff5e986d36321e5f6e04e19f6a61f7083f5'}
REMOTE='https://github.com/Igorr112323/Smarty_Chumkov'
HEAD='735172a0af234c1379d8635ccd96041cb58d3e12'
BRANCH='arena/a2172796-smarty-chumkov'
PREVIOUS='5f85fd9d78efeb2d645c415292cebce258ecd11dd4f08e985ab2cedb0d7698a6'
CHANNEL='tools/wave63/'
def sha(b):return hashlib.sha256(b).hexdigest()
def h(p):return sha(p.read_bytes())
def manifest(dir,expected):
    prefix=dir.resolve(strict=True)
    bad=[]
    total=0
    for name,(length,value) in expected.items():
        assert '..' not in name and '\\' not in name and not name.startswith('/') and ':' not in name
        p=prefix/name
        if not p.is_file():bad.append([name,'missing']);continue
        assert p.resolve()==p and prefix in p.parents and not p.is_symlink()
        if p.stat().st_size!=length or h(p)!=value:bad.append([name,'different'])
        else:total+=length
    return {'n':len(expected),'match':len(expected)-len(bad),'verified_bytes':total,'exceptions':bad}
def git(repo,*args):
    env=dict(os.environ,GIT_OPTIONAL_LOCKS='0',GIT_ALLOW_PROTOCOL='file',GIT_NO_LAZY_FETCH='1',GIT_TERMINAL_PROMPT='0')
    return subprocess.check_output(['git','--no-optional-locks','-c','safe.directory='+repo.as_posix(),'-c',
           'core.fsmonitor=false','-C',str(repo),*args],env=env)
def status(repo,expected,allowed_new):
    raw=git(repo,'status','--porcelain=v1','-uall')
    records=raw.decode('utf8').splitlines()
    new=[x for x in records if x.startswith('?? '+CHANNEL)]
    before=[x for x in records if x not in new]
    assert before==expected['status'] and len(before)==75
    assert sha(('\n'.join(before)+'\n').encode())==expected['status_sha']
    assert allowed_new or not new
    assert git(repo,'branch','--show-current').decode().strip()==BRANCH==expected['branch']
    assert git(repo,'rev-parse','HEAD').decode().strip()==HEAD==expected['head']
    files=sha(git(repo,'ls-files','-s','-z'))
    assert files==expected['index_entries']
    assert git(repo,'remote','get-url','origin').decode().strip().removesuffix('.git')==REMOTE
    core=dict(head=HEAD,branch=BRANCH,entries=files,base_rows=len(before),base_status=expected['status_sha'],
              status_sha256=sha(raw),rows=len(records),untracked_extra=len(new),staged=0)
    return core,[x[3:] for x in new]
def perform(w,source,folder,post):
    assert __debug__ and w.drive==folder.drive=='F:' and source.drive=='C:'
    root=w.parents[1]
    back=root/'backup'
    indexes={}
    for key,digest in KEYS.items():
        path=back/(key+'.json')
        assert h(path)==digest
        indexes[key]=json.loads(path.read_bytes())
    original=source/'work/repo'
    repo=w.parent/'repo'
    assert indexes['source']['git']==indexes['changes']['git']==indexes['project']['git']
    assert indexes['project']['verified_files']==815 and len(indexes['source']['skipped_from_sparse'])==94
    expected=indexes['changes']['git']
    old_git,_=status(original,expected,False)
    copy_git,extra=status(repo,expected,post)
    prior=indexes['legacy-changes']['git']
    legacy=dict(branch=prior['branch'],head=prior['head'],index_entries=prior['index_entries'],status_sha=prior['status_sha'],
                counts=collections.Counter(x[:2] for x in prior['status']))
    assert legacy['counts']=={' M':5,'??':385}
    layout={'changes':[back/'changes',original,repo],'source':[back/'source',original,repo],
            'open63':[back/'open63',source/'work/w63',w],
            'training62':[back/'training62',source/'work/w63',w],
            'legacy-changes':[back/'legacy-changes'],'resources':[root],
            'previous-open':[source/'outputs',root/'outputs']}
    checks={}
    for group,dirs in layout.items():
        for i,d in enumerate(dirs):
            name=group+'-'+str(i)
            info=manifest(d,indexes[group]['files'])
            print(name,info['match'],info['n'],info['verified_bytes'],[x for x in info['exceptions']][:4])
            checks[name]=info
    assert h(source/'outputs/SHA256SUMS.txt')==h(back/'checksums62.txt')==PREVIOUS
    assert indexes['previous-open']['manifest']==PREVIOUS
    contract=h(source/'work/contract.txt')
    assert contract=='1defc771a562d99586d86d503e9b7f96b6b683e51c8abd1e017936f60f019a17'
    data=dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),user_tree=old_git,
              repository=copy_git,legacy_backup=legacy,checks=checks,previous_report=PREVIOUS,contract=contract,
              indices=KEYS,space={i:shutil.disk_usage(i+':/').free for i in 'CF'},program=h(Path(__file__)))
    if post:
        assert extra and all(x.startswith(CHANNEL) for x in extra)
        binding=json.loads((folder/'transfer.json').read_bytes())
        assert binding['n']==len(extra)
        names={CHANNEL+x for x in binding['paths']}
        assert names==set(extra)
        files=manifest(repo/CHANNEL,binding['paths'])
        assert files['n']==files['match']
        data['new_source_files']=files
        data['transfer']=h(folder/'transfer.json')
    else:assert not extra and old_git==copy_git
    print('Git',old_git,copy_git,flush=True)
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/('after.json' if post else 'before.json')
    with path.open('xb') as f:f.write(json.dumps(data,sort_keys=True,indent=2).encode()+b'\n')
    print(path.name,h(path))
    return data
if __name__=='__main__':
    assert sys.argv[1:] in (['before'],['after']) and __debug__
    w=Path(os.environ['WORK63']).resolve(strict=True)
    source=Path(os.environ['COPYFROM63']).resolve(strict=True)
    folder=w/'publication/recovery'
    info=perform(w,source,folder,sys.argv[1]=='after')
    assert all(not row['exceptions'] for row in info['checks'].values())
