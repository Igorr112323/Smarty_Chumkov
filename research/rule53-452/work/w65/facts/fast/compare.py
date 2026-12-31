"""Verify saved observations and SHA commitments without loading the rule."""
from pathlib import Path
import sys
import os
import re
import json
import hashlib
ROOT=Path(__file__).resolve().parent
assert ROOT == Path('F:/Smarty_Chumkov_work/work/w65/facts/fast')
assert Path(os.environ['TEMP']).resolve()==ROOT/'scratch'
assert sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode and sys.flags.utf8_mode and not sys.flags.optimize
assert len(sys.argv)==2 and re.fullmatch('[a-z][a-z0-9]{1,20}',sys.argv[1])
def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
def read(file):
    return json.loads(file.read_bytes())
reg=ROOT/'registration.json'
assert sha(reg)=='bd3b81eb4ccc9b015e015c40e0c769bbb29d7a0e22520f1edf11c60c88b78080'
for key,val in read(reg)['sha'].items():
    assert sha(ROOT/key)==val,key
abi_list=('3.10.11','3.12.14')
dir=ROOT/'runs'/sys.argv[1]
outputs={}
for v in abi_list:
    sub=dir/v
    gate=read(sub/'begin.json')
    end=read(sub/'complete.json')
    assert gate==dict(abi=v,registration=sha(reg),tag=sys.argv[1])
    assert end['start']==sha(sub/'begin.json') and end['abi']==v
    assert end['synthetic'] and end['n']==1769 and end['issues']==0
    assert end['totals']==sha(sub/'totals.json')=='3229be1610244efb07bc5efa56eff019ecf7182a60fe823e6115a56cd969014b'
    totals=read(sub/'totals.json')
    assert totals['registration']==sha(reg) and not totals['issues']
    assert totals['observations']==sha(sub/'results.json')
    assert sum(totals['count'].values())==len(read(sub/'results.json'))==1769
    assert totals['probes']==dict(comparisons=2748,interleaved=178,pieces=979)
    outputs[v]=sha(sub/'complete.json')
for f in ('totals.json','results.json'):
    assert (dir/abi_list[0]/f).read_bytes()==(dir/abi_list[1]/f).read_bytes()
record=dict(synthetic=True,agreement=True,registration=sha(reg),totals=end['totals'],observations=totals['observations'],
            receipts=outputs,samples=end['n'],issues=end['issues'],operations=totals['counts'],probes=totals['probes'],
            sizes=totals['bytes'],summary_utility=sha(Path(__file__)),replay=sha(ROOT/'replay.ps1'))
out=dir/'verified.json'
with out.open('xb')as f:
    f.write((json.dumps(record,sort_keys=True,indent=2)+'\n').encode())
print('verified',sha(out))
