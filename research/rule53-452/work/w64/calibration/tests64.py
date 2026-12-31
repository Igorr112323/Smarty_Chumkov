"""Offline self-check for a former build, never consumes real registry rows."""
from __future__ import annotations
from pathlib import Path
import re
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import m8_64 as m


def negative_tests():
    tested=[]
    def expect(why,fn,*args):
        try:
            fn(*args)
        except m.AuditError as error:
            if str(error)!=why:
                raise RuntimeError('unexpected rejection')
            tested.append(why)
        else:
            raise RuntimeError('missing rejection '+why)
    row=dict(raw=m.F(1,2),expect=.5)
    out=dict(estimate=.5,raw=.5,event='observation',index=0,verify_ns=1,**dict.fromkeys(m.FLAGS,True))
    expect('digest_mismatch',m.equal_hash,'0'*64,'1'*64)
    expect('range_estimate',m.check_one,row,dict(out,estimate=1.01))
    expect('range_estimate',m.check_one,row,dict(out,estimate=float('nan')))
    expect('metadata_non_authorship',m.check_one,row,dict(out,non_authorship=False))
    expect('signal_disagreement',m.check_one,row,dict(out,raw=.1))
    expect('worker_timer',m.check_one,row,dict(out,verify_ns=0))
    frame=[dict(event='worker',proof={}),out,out,dict(event='end',n=2)]
    expect('observation_index',m.align,[row,row],frame,{})
    expect('incomplete_journal',m.align,[row,row],frame[1:],{})
    expect('zero_signal_variance',m.identity,[1]*3,[1]*3)
    expect('nonidentity_leaveout',m.identity,[0,1,2],[0,1,3])
    train,val=m.imaginary64.sandbox_pools()
    _,quality,_=m.product_inputs()
    expect('duplicate_source_id',m.separation,dict(train=train+[train[0]],val=val),quality)
    expect('overlapping_sources',m.separation,dict(train=train,val=val+[dict(train[0],split='val')]),quality)
    return tested


def main(label):
    if not re.fullmatch('rehearsal[0-9]{2}',label):
        raise ValueError('use rehearsalNN')
    reg,_=m.check_files()
    tests=negative_tests()
    train,val=m.imaginary64.sandbox_pools()
    out=m.HERE/label
    result=m._evaluate(out,dict(train=train,val=val),m.PRIOR,reg['baseline'],'Q-18651',tests=tests)
    print(m.blob(result).decode('utf8'))
    if not result['accepted_procedure'] or result['official'] or result['protocol_passed'] is not None:
        return 2
    metrics=m.read(out/'metrics.json')
    proof=m.read(out/'source.json')['calibration_observations']
    if len(proof['single'])!=60 or len(proof['groups'])!=12 or result['product_calls']!=330:
        raise RuntimeError('incorrect coverage')
    if not all(z['total']['max_error']=='0' for z in metrics['mechanical'].values()):
        raise RuntimeError('fictional source test')
    for name,h in result['evidence'].items():
        m.equal_hash(m.digest(out/name),h)
    m.equal_hash(m.digest(out/'summary.json'),result['report_sha256'])
    print('Validated',len(tests),'expected failures and',len(result['evidence']),'receipts')
    return 0


if __name__=='__main__':
    sys.exit(main(sys.argv[1]))
