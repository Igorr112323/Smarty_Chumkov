"""Copy only sealed software and the manifest. Never import the product."""
from evidence65 import *
from zipfile import ZipFile
HERE=Path(__file__).resolve()
KIT=U/'kit'
TO=O/'local'
NAME='spanver-0.2.3+rule53.zip'
APP='spanver-0.2.3.exe'
SIGNED={'plan.md':'24eac1818323afd4a0a5a5e5951c79fc37bf2e745df164b3b29eb556f580338d',
        'Inspect-Release.ps1':'46e285f36c21770847fa4b2c9560f0119d053afc797cea310931a578d3eb4354',
        'README.md':'698f63f9eb04ba032dc25a20e8ab2e610d489b74bf790aae998d28444ec95202'}
def audit_setup():
    validate()
    for k,h in SIGNED.items():check(KIT/k,h)
    return dict(controls=SIGNED,tools=sha(D/'evidence65.py'),copier=sha(HERE),source=REG,release='rule53-vessel-2')
def build(decision,setup,proof):
    assert read(TO.parent/'kit-preflight.json',setup)==audit_setup()
    identity=read(U/'qualification/release.json',decision)
    evidence=read(O/'transfer/vsl1/proof.json',proof)
    check(U/'package/proof/vsl1/complete.json',identity['transfer'])
    assert identity['method']=='rule53-vessel-2' and identity['folder']=='package/integrated/i9a/copy-1'
    assert identity['technical_comparisons']==80
    assert identity['zip_sha256']=='335b194cdf20fbffa7f1e9af79c437d336999e63e8093c1b766be0c9176a3024' and identity['zip_bytes']==585900
    native=identity['deployed']
    assert native['exe']=='15cdbb270a1c0b46fc01fbad84a8f479a9ac139039d786176abd5589bc52bb7f' and native['bytes']==6656885
    assert native['path']=='native/run-vessel9/'+APP
    box=U/identity['folder']
    assert sha(box/'receipt.json')==identity['receipt_sha256']=='87037a47053604aa63395b3ec4605e155017a820e4b1a7a6a1ce5a7d129f5c11'
    assert read(box/'receipt.json')['recipe']==identity['recipe']
    members=read(box/'members.json',identity['members'])
    assert len(members)==136 and members['SHA256SUMS.txt']==identity['manifest']
    sources={NAME:(box/NAME,identity['zip_sha256']),APP:(U/native['path'],native['exe']),
       'members.json':(box/'members.json',identity['members']),'SHA256SUMS.txt':(box/'expanded/SHA256SUMS.txt',identity['manifest'])}
    for k in ('README.md','Inspect-Release.ps1'):sources[k]=(KIT/k,SIGNED[k])
    for n,(source,pin)in sources.items():check(source,pin)
    if not TO.exists():TO.mkdir()
    assert TO.resolve()==TO and not TO.is_junction()
    checks={k:save(TO/k,src.read_bytes())for k,(src,pin)in sources.items()}
    assert checks=={k:pin for k,(src,pin)in sources.items()}
    with ZipFile(TO/NAME)as z:
        assert len(z.infolist())==len(members) and set(z.namelist())==set(members)
        assert z.testzip()is None
        for k,h in members.items():
            assert hash_bytes(z.read(k))==h and sha(box/'expanded'/k)==h
    lines=''.join(h+'  '+k+'\n'for k,h in sorted(checks.items()))
    checks['FILES.sha256']=save(TO/'FILES.sha256',lines.encode('ascii'))
    assert set(n.name for n in TO.iterdir())==set(checks)
    doc=dict(setup=setup,frozen=decision,verification=proof,acceptance=False,files=checks,method=identity['method'],
       transfer=identity['transfer'],rules=identity['recipe']['settings'],zip_size=(TO/NAME).stat().st_size,exe_size=(TO/APP).stat().st_size)
    print('Owner copy',save(O/'local-files.json',encoded(doc)+b'\n'))
if __name__=='__main__':
    if sys.argv[1:]==['prepare']:print('Verified controls',save(O/'kit-preflight.json',encoded(audit_setup())+b'\n'))
    else:
        assert len(sys.argv)==4
        build(*sys.argv[1:])
