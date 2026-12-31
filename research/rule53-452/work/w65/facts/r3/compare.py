"""Read-only verification of R3 B records and both ABI transcripts. Save one new receipt."""
from pathlib import Path
import hashlib
import json
import os
import re
import sys
ROOT=Path(__file__).resolve().parent
assert ROOT==Path('F:/Smarty_Chumkov_work/work/w65/facts/r3')
assert Path(os.environ['TEMP']).resolve()==ROOT/'scratch'
assert sys.flags.isolated and sys.flags.utf8_mode and sys.flags.dont_write_bytecode and sys.flags.no_site and not sys.flags.optimize
assert len(sys.argv)==2 and re.fullmatch('[a-z][a-z0-9]{0,20}',sys.argv[1])
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def load(f):
    return json.loads(f.read_bytes())
reg=ROOT/'b/registration.json'
assert sha(reg)=='b617b15efe4a712000ee9918b6d026b196d1e6eb892252dfb6636f07fa6a57cd'
rec=load(reg)
for path,pin in rec['sha'].items():
    assert sha(ROOT/path)==pin
batch=ROOT/'runs'/sys.argv[1]
receipts={}
abis=('3.10.11','3.12.14')
for abi in abis:
    base=batch/abi
    receipt=load(base/'complete.json')
    begin=load(base/'begin.json')
    totals=load(base/'totals.json')
    extra=load(base/'additional.json')
    assert receipt['abi']==begin['abi']==abi and receipt['tag']==begin['tag']==sys.argv[1]
    assert receipt['edition']==begin['edition']=='b' and receipt['issues']==0 and receipt['synthetic']
    assert receipt['begin']==sha(base/'begin.json')
    assert receipt['totals']==sha(base/'totals.json')=='4abbc709ae221a63d56e930dfb3e28ed0534fb017aaa8a44d92b9eb0c5f34d41'
    assert receipt['rows']==totals['rows']==sha(base/'observations.json')
    assert sha(base/'additional.json')=='ee3a281b2d30cabf6b73114b78236d2cf8877bbbdc7b0d827e6254ea67519805'
    assert not totals['issues'] and not extra['failures'] and totals['synthetic'] and extra['synthetic']
    assert totals['registration']==extra['input']==begin['registration']==sha(reg)
    assert extra['source']==totals['zip']['r3']['sha256']==sha(ROOT/'b/facts65.py')
    assert extra['expected']==extra['actual'] and extra['count']==extra['match']==78
    stages=totals['stages']
    expected={'new.original':461,'new.additional':232,'new.new':642,'new.conflict':79,'r2.original':461,'r2.additional':232}
    assert stages.keys()==expected.keys()
    for key,n in expected.items():
        row=stages[key]
        assert row['actual']==row['expected'] and row['n']==row['valid']==row['repeat']==row['exact']==n
    for stage in ('original','additional'):
        assert stages['new.'+stage]==stages['r2.'+stage]
    receipts[abi]=sha(base/'complete.json')
for f in ('observations.json','totals.json','additional.json'):
    assert (batch/abis[0]/f).read_bytes()==(batch/abis[1]/f).read_bytes()
data=dict(tag=sys.argv[1],synthetic=True,agreement=True,per_abi=1492,matching=1492,engine=totals['zip'],
          registration=sha(reg),oracle=rec['sha']['oracle.json'],receipts=receipts,
          outputs={f:sha(batch/abis[0]/f)for f in ('observations.json','totals.json','additional.json')},
          utility_sha=sha(Path(__file__)),replay=sha(ROOT/'replay.ps1'),
          categories={k:v for k,v in stages.items()if k.startswith('new.')},
          follow={k:v for k,v in extra.items() if k in ('count','match','expected','actual')})
b=(json.dumps(data,sort_keys=True,indent=2)+'\n').encode('utf8')
with (batch/'verified.json').open('xb') as fp:
    fp.write(b)
print('verified',hashlib.sha256(b).hexdigest(),data['matching'],data['engine'])
print('transcript',data['outputs'])
