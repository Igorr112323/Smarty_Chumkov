"""Read only both native build attempts after the summary-field exception."""
from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
import release52b as a
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert a.shafile(root/'release52b.py')=='adaeff51f2254e413a2ff3137d232568fa0aa6084513f777cf5787c19831dd0e'
ex=root/'release-exe-xgp'
assert a.shafile(ex/'failure.json')=='b77287a7542ecfd733851839342c114110a070685e8bf88c120f429db515dbc3'
native=ex/'native'
assert a.shafile(native/'result.json')=='fdf72af41a21019a5343053a75436e43cdd616f230fd5379e09789ff5fa0197f'
job=a.task_limits()
digest='e53b9ca796285de35d77c8033d8862aaa5c9dfdc1376ce8d4b25a3762181c8a8'
pin=a.verify_inputs('XGP-196',a.read(ex/'input.json'),digest)
z=root/'release-zip-xgp'
expected='f95dfa624be8dab5b98bcaeaf7aab2606c91d5a4e8219be35230187fa1bc647b'
assert a.shafile(z/'summary.json')=='f9a6ad2dbbf24268dd56d276acfac7867211f66f59553e912db1de5479f356e1'
files=a.trust_zip(z,'XGP-196',pin,digest,expected)
result=json.loads(a.read(native/'result.json'))
assert 'manifest' not in result and result['zip']==expected
assert result['exe']==result['second']=='05aa7d82ce1240e116d8962e99e1b047fe4227c434ded730d33452c4a00ee349'
first=None
for i in [1,2]:
    d=native/f'build-{i}'
    r=d/'receipt.json'
    assert a.shafile(r)==result['builds'][i-1]
    row=json.loads(a.read(r))
    assert row['manifest']==a.sha(files['SHA256SUMS.txt'])=='5a02a2a830971b2eb907c18d1e837bec56de63b520189b0a647a513a5a90e651'
    assert row['zip']==expected and row['sha256']==result['exe']
    raw=d/'dist/spanver.exe'
    assert a.read(raw)==a.read(native/'spanver-0.4.1.exe')
    assert all(a.read(d/'src'/name)==body for name,body in files.items())
    stat=a.pe.inventory(raw,result['exe'],files,'XGP-196')
    if first is not None:assert first==stat
    first=stat
    print(i,stat['counts'],stat['comparison']['matched'],a.sha(a.receipt(stat)),flush=True)
print('Static only',job())
