"""Link the locked clients, training replay, platform tests and confirmation tools. No inference."""
from qpaths64 import *
from sealinputs64 import add,recheck,tools_pin
import quality_refs64 as quality
import release_evidence45 as evidence
from calibration import m8_64
PINS={
 'review/Session64.ps1':'faaf1c9e4b3dd0a2f82d8d1e74d154c7585f36882951a3e10bc76484e6c57fca',
 'qualification/registration.json':'757d19b1b181d8051392619d5e6b3a5b689000cb3dea1974795b3159717be803',
 'qualification/freeze/R45-static.json':'bd4ef7ecc5355e9a8bbffb663c0e4043407162f857df7e28b000955c3234fa6f',
 'qualification/release_evidence45.py':'922e0c8673e186d73e28afc56b09e68ab7069058c94a3be55ef6f3e03dc5d4de',
 'qualification/names/initial.json':'729cb738a705f0ff53e6501225511dfd2b728962f9ef4000359e9326e3f9c456',
 'qualification/port46b/plan.md':'7ca2da7f09984b950211bcfa78024fd4f87ea077f9a312eff1759676403d101e',
 'qualification/speed47/input.json':'cbd4b4bf3b2577d08cedd356e39e0b59eb2dade2b9aeaa3515c96f2150793a77',
 'regression/manifest7.json':'c794bf06a36528a1ea4d9572058aeb4ce9625f2297b8f87625a0a03ed07c2c93',
 'regression/admissions7.json':'d048f27d8e5fc3d0fd64f501550b2762d5f029560916713c2feaf1342b673cb6',
 'regression/run7.py':'12767851869c2df54765ce5de0f1c34531045358f1d058bc95ff05373bb9bf1e',
 'regression/HANDOFF7.md':'fa843d7914c0df18ee1aea1dbffb582679527fcf189b776d769dd5717e711b27',
 'clientsnext/HANDOFF.md':'1b30803e6858102ceb6df4b620f29a238e3e6aae7f3300ae37ea97ec9f117f19',
 'calibration/HANDOFF.md':'920c9e0443bc4bec03002aa90fef75b47d448bee103800ca59dca1b026479ff4',
 'calibration/code.json':'4500029fd9aa52f6584bf6c9b9628fa4ed1b25d0ccd9c6c2fc0cbf9dc2d83ae1',
 'calibration/registration.json':'c342ee98c75fe7192d44809b191bca0711422b060d346c3ad9707f3ec0e370d9',
 'review/exact/set43/complete.json':'359dde54734e415d82be0df0a88b48e1aedea45ff00f61c768718b15b9320e01',
 'review/exact/set44/complete.json':'230dc92e8f6a76223e22fd3adcc20d2f6603abeab803e34930ce7acbca3f96cb',
 'xgr/lock.json':'fb547a1b4db362ae63d37fa38d2dd33aa4806e112739210a385de1902f29e22d',
 'xgr/results.json':'e2aa0a1ffecf09364c39f6aacad232e80a7f5c6f752dea1aa9b406e01677f1d1',
 'xgr/plan.md':'e4e6f87aa493b5cc6b0906c5c0101077d6d48bb791e575ef402c79ad5114f60b',
 'xgr/full.json':'82851fb9f6de397515121d6413ee2446246245a23dd97df40fa2e7ddfdb2acae'}
EMPTY=[D/'open150',D/'m7',D/'timing',D/'supplement/contrast',D/'storage/confirmation',
       W/'clientsnext/confirmation',W/'regression/confirmation',W/'calibration/confirmation',W/'posix/confirmed']
def fresh():
    for folder in EMPTY+[D/'release-lock.json']:
        assert not folder.exists() and not folder.is_symlink(),folder
        assert folder.resolve()==folder
def validate(pins):
    fresh()
    add(pins,Path(__file__).resolve())
    for n,s in {**PINS,**evidence.PROOF}.items():add(pins,W/n,s)
    a=read(D/'freeze/R45-static.json')
    assert a['verified'] and not a['executed'] and not a['release'] and len(a['pins'])==874
    for n,s in a['pins'].items():add(pins,BASE/n,s)
    for n,s in read(D/'speed47/input.json')['setup']['files'].items():add(pins,W/n,s)
    quality.fixed(pins)
    reg=W/'regression'
    manifest=read(reg/'manifest7.json');adm=read(reg/'admissions7.json')
    assert not manifest['ci_equivalent'] and manifest['revision']=='R64.7'
    assert manifest['head']==read(W/'registration.json')['base']
    assert len(manifest['nodes'])==len(set(manifest['nodes']))==70
    assert len(manifest['allowlist'])==86 and len(manifest['vendor'])==470
    assert adm['issuer']=='R45' and adm['manifest']==sha(reg/'manifest7.json')
    assert adm['results'].keys()=={'L46','L47'}
    assert adm['totals']==dict(negative_rejected=132,technical_passed=2,unexpected=0)
    for path,record,count in [(reg,manifest['controls'],54),(reg/'pinned',manifest['inputs'],19)]:
        assert len(record)==count
        for name,v in record.items():add(pins,path/name,v)
    cx=W/'clientsnext'
    cm=read(cx/'manifest.json');cf=read(cx/'next.json')
    assert len(cm['scripts'])==21 and not cm['external']
    assert manifest['formats']['clients']['manifest']==sha(cx/'manifest.json')
    assert cf['same_before_script'] and cf['same_inputs'] and cf['unchanged']==13 and cf['wrong_version_rejected_both_ways']
    src,codes=m8_64.check_files()
    for path,sig in src['inputs'].items(): add(pins,ROOT/path,sig)
    for file,d in codes.items():add(pins,W/'calibration'/file,d)
    add(pins,BASE/'outputs/wave63/REQUIREMENTS.md',src['requirements'])
    add(pins,V/'code/checkmix63.py',src['former'])
    add(pins,ROOT/'tools/data_quality.py',m8_64.QUALITY)
    for p in [W/'review/present64.py',W/'review/panel-check64.cjs',W/'review/checkpointG64.py',W/'review/status-301608.json']:
        add(pins,p)
    for name in ['techgo01','techgo02','techgp01']:
        p=D/'portable'/name
        assert not (p/'complete.json').exists()
        add(pins,p/'start.json')
    assert read(W/'xgr/lock.json')['chosen']['M']==6
    a=read(W/'xgr/results.json')['metrics']
    b=read(W/'xgp/results.json')['metrics']
    for part in ['v7.C','v7.T','gkf.C','gkf.T']:
        assert a[part]['6']==b[part]['196']
    return dict(admissions=adm['totals'],regression=sha(reg/'manifest7.json'),checker=sha(reg/'run7.py'),
                nodes=len(manifest['nodes']),browser_manifest=sha(cx/'manifest.json'),public_data_opened=False,
                m8_integrity=sha(W/'calibration/code.json'),untouched_targets=len(EMPTY),held_authorized=False)
def test():
    assert sys.argv[1:]==['test']
    pins,procedures=tools_pin()
    data=validate(pins)
    recheck(pins)
    print('Preflight',len(pins),data)
    print('static',write_json(D/'freeze/static45.json',dict(inputs=pins,summary=data,technical=True,preflight_only=True)))
if __name__=='__main__':test()
