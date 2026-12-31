"""Fresh synthetic statements only. No verify, select or product entry point."""
from pathlib import Path
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import io
import json
import math
import os
import re
import sys
import traceback

ROOT = Path(__file__).resolve().parent
assert ROOT == Path('F:/Smarty_Chumkov_work/work/w65/factcheck')
assert Path(os.environ['TMP']).resolve() == ROOT / 'scratch'
assert sys.flags.no_site and sys.flags.isolated and sys.flags.utf8_mode and sys.dont_write_bytecode
assert not sys.flags.optimize and len(sys.argv)==2 and re.fullmatch('[a-z][a-z0-9]{1,16}',sys.argv[1])
ABI = sys.version.split()[0]
assert ABI in ('3.10.11','3.12.14')
OUT = ROOT/'runs'/sys.argv[1]/ABI
OUT.mkdir(parents=True)
ENTRY = ROOT.parent
MOD = {
    "__init__.py": "lazy2/l2/copy-1/expanded/spanver/__init__.py",
    "module.py": "lazy2/l2/copy-1/expanded/spanver/module.py",
    "locate.py": "lazy2/l2/copy-1/expanded/spanver/locate.py",
    "types.py": "lazy2/l2/copy-1/expanded/spanver/types.py",
    "logic65.py": "lazy2/l2/copy-1/expanded/spanver/logic65.py",
    "support_windows.py": "lazy2/l2/copy-1/expanded/spanver/support_windows.py",
    "protocol_candidates.py": "lazy2/l2/copy-1/expanded/spanver/protocol_candidates.py",
    "russian_stem.py": "lazy2/l2/copy-1/expanded/spanver/russian_stem.py",
    "evidence34.py": "lazy2/l2/copy-1/expanded/spanver/evidence34.py",
    "lean_terms65.py": "lazy2/l2/copy-1/expanded/spanver/lean_terms65.py",
    "rule53.py": "lazy2/l2/copy-1/expanded/spanver/rule53.py",
    "_rules53/__init__.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/__init__.py",
    "_rules53/rule42.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule42.py",
    "_rules53/rule43b.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule43b.py",
    "_rules53/rule44.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule44.py",
    "_rules53/rule46.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule46.py",
    "_rules53/rule47.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule47.py",
    "_rules53/rule48.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule48.py",
    "_rules53/rule53.py": "lazy2/l2/copy-1/expanded/spanver/_rules53/rule53.py",
    "frame65.py": "bridge/frame65.py",
    "lazyframe.py": "lazy2/l2/copy-1/expanded/spanver/frame65.py",
    "faith65b.py": "meaning/faith65b.py",
    "facts65.py": "meaning/facts65.py"
}
TYPES = ('number','temporal','entity','contradiction','scope','omission','unsupported_addition')
STAGES = ('E','D','A','L','P','F')


def guard(event, fields):
    if event.startswith(('subprocess.','socket.','os.spawn','os.system')):
        raise PermissionError(event)
    if event=='import':
        name=fields[0]
        if name.startswith('spanver.'):
            sub=name[8:].replace('.','/')
            if sub+'.py' not in MOD and sub+'/__init__.py' not in MOD:
                raise PermissionError(name)


def j(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def fixed(path,signature):
    assert path.is_file() and not path.is_symlink()
    b=path.read_bytes()
    assert sha(b)==signature, path.name
    return b


def write(path,payload):
    path.parent.mkdir(exist_ok=True,parents=True)
    b=payload if type(payload) is bytes else j(payload)+b'\n'
    with path.open('xb') as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    return sha(b)


def make_package():
    reg=json.loads((ROOT/'registration_b.json').read_bytes())
    assert reg['source'] == MOD and set(reg['sha']) == set(MOD.values()) | {'meaning/plan.md'}
    assert reg['local']['oracle.json']=='3977563a1fe561f05ae0cc58626510186d50453446a1abf72a1e28f456fe0427'
    assert set(reg['local'])=={'oracle.json','prepare.py','plan.md','examples.py','audit_b.py'}
    for key,expected in reg['local'].items():
        fixed(ROOT/key,expected)
    fixed(ENTRY/'meaning/plan.md',reg['sha']['meaning/plan.md'])
    pk=OUT/'src/spanver'
    for key,src in MOD.items():
        expected=reg['sha'][src]
        assert write(pk/key,fixed(ENTRY/src,expected))==expected
    rows=json.loads((ROOT/'oracle.json').read_bytes())
    assert len(rows)==99 and len({x['id']for x in rows})==99
    sys.path.insert(0,str(pk.parent))
    import spanver.frame65 as frame
    import spanver.lazyframe as lazy
    import spanver.rule53 as early
    import spanver.evidence34 as ev
    import spanver.faith65b as faith
    return rows,(frame,lazy,early,ev,faith)


def normalized(answer, result):
    if result is None:
        return None
    assert type(result) is list
    normalized=[]
    last=-1
    for s in result:
        assert type(s)is dict and set(s)=={'start','end','risk','confidence','type'}
        i,k,t=s['start'],s['end'],s['type']
        assert type(i) is type(k) is int and last<i<=k<len(answer)
        assert t in TYPES and type(s['risk']) in (int,float)
        assert math.isfinite(s['risk']) and 0<=s['risk']<=1 and s['risk']==s['confidence']
        last=k
        normalized.append([i,k,t])
    return normalized


def score(expected, actual):
    exact = expected==actual
    if expected is None:
        status='defer_ok' if exact else ('ambiguous_marked' if actual else 'ambiguous_supported')
    elif not expected:
        status='support_ok' if exact else ('support_deferred' if actual is None else 'false_mark')
    elif actual is None:
        status='error_deferred'
    elif not actual:
        status='error_supported'
    elif exact:
        status='error_exact'
    elif len(expected)!=len(actual):
        status='count'
    else:
        type_equal=all(x[2]==y[2] for x,y in zip(expected,actual))
        loc_equal=all(x[:2]==y[:2] for x,y in zip(expected,actual))
        status='coordinates' if type_equal else ('label' if loc_equal else 'coordinates_and_label')
    cover=None
    if expected:
        cover=bool(actual and len(expected)==len(actual) and all(
            x[2]==y[2] and 2*max(0,min(x[1],y[1])-max(x[0],y[0])+1) >= x[1]-x[0]+1
            for x,y in zip(expected,actual)))
    return dict(exact=exact,half=cover,status=status)


def observe(case,mod):
    a,d=case['answer'],case['document']
    frame,lazy,early,ev,faith=mod
    literal=[m.literal(m.canon(a),m.canon(d)) for m in (frame,lazy,early)]
    assert len(set(literal))==1
    e=ev.direct(a,d)
    normalized(a,e)
    m=re.search(r'[^\W\d_]+',a)
    profiles=dict(empty=[],weak=[ev.span(0,len(a)-1,.57,'unsupported_addition')],
                  strong=[ev.span(m.start(),m.end()-1,.95,'entity')])
    if e:
        profiles['evdirect']=deepcopy(e)
    fallback=faith.decide(a,d,None)
    table={}
    for kind,raw in profiles.items():
        untouched=deepcopy(raw)
        direct=frame.distinct(raw,a,d)
        assert direct==lazy.distinct(raw,a,d)
        before=deepcopy(direct)
        later=faith.decide(a,d,direct)
        assert direct==before
        immediate=early._direct(raw,a,d)
        assert not literal[0] or immediate==[]
        with_guard=faith.after_direct(deepcopy(immediate),a,d) if immediate is not None else later
        bypass=immediate if immediate is not None else later
        assert raw==untouched
        values=dict(E=immediate, D=direct, A=later, L=bypass, P=with_guard,F=fallback)
        state={}
        for stage,out in values.items():
            row=normalized(a,out)
            state[stage]=dict(score(case['expected'],row),spans=row,
                              risk=[x['risk'] for x in out] if out is not None else None)
        table[kind]=dict(raw=raw,values=state)
    return dict(id=case['id'],family=case['family'],expected=case['expected'],
                literal=literal[0],direct=e,profiles=table)


def aggregate(records):
    out={}
    for profile in ('empty','weak','strong','evdirect'):
        subset=[x for x in records if profile in x['profiles']]
        def row(x,k):
            return x['profiles'][profile]['values'][k]
        summary={}
        for stage in STAGES:
            v=[row(x,stage) for x in subset]
            summary[stage]=dict(count=len(v), exact=sum(x['exact'] for x in v),
                         typed_half=sum(x['half'] is True for x in v),marked_oracles=sum(x['half'] is not None for x in v),
                         statuses=dict(Counter(x['status'] for x in v)))
        changes={}
        for k,l in [('D','A'),('A','L'),('A','P'),('L','P'),('A','F')]:
            changes[k+l]=[x['id'] for x in subset if row(x,k)['spans']!=row(x,l)['spans']]
        changes['compared_to_empty']=[x['id'] for x in subset
              if row(x,'A')['spans'] != x['profiles']['empty']['values']['A']['spans']]
        out[profile]=dict(summary=summary, changes=changes,
                          early_fired=sum(row(x,'E')['spans'] is not None for x in subset))
    return out


def main():
    sys.addaudithook(guard)
    start=write(OUT/'begin.json',dict(abi=ABI,reg=sha((ROOT/'registration_b.json').read_bytes())))
    rows,modules=make_package()
    observed=[]
    failures=[]
    for case in rows:
        try:
            observed.append(observe(case,modules))
        except Exception:
            failures.append(dict(id=case['id'],details=traceback.format_exc()))
    assert 'spanver.product' not in sys.modules and 'spanver.__main__' not in sys.modules
    for name,m in sys.modules.items():
        if name=='spanver' or name.startswith('spanver.'):
            assert Path(m.__file__).resolve().is_relative_to(OUT/'src/spanver')
    assert len(rows)==len(observed)+len(failures)
    fp=write(OUT/'rows.json',observed)
    per=aggregate(observed)
    totals=dict(attempted=len(rows),valid=len(observed),failures=failures,
                literal=sum(x['literal']for x in observed), profiles=per)
    agg=write(OUT/'counts.json',totals)
    f=io.StringIO(newline='')
    w=csv.writer(f,lineterminator='\n')
    w.writerow(('id','family','profile','literal','stage','expected','actual','risks','exact','typed_half','status'))
    for x in observed:
        for k,v in x['profiles'].items():
            for stage,cell in v['values'].items():
                w.writerow([x['id'],x['family'],k,x['literal'],stage,json.dumps(x['expected']),
                            json.dumps(cell['spans']),json.dumps(cell['risk']),cell['exact'],cell['half'],cell['status']])
    table=write(OUT/'comparison.csv',f.getvalue().encode())
    receipt=dict(abi=ABI,begin=start,observations=fp,aggregates=agg,csv=table,
                 valid=len(observed),failures=len(failures),synthetic=True)
    print('receipt',ABI,write(OUT/'complete.json',receipt),'records',fp,'aggregates',agg,'errors',len(failures))
    if failures: print(failures[:1])
    for k,v in per.items():
        print(k,'strict',[(s,o['exact'],o['count'])for s,o in v['summary'].items()],
              'differences vs empty',v['changes']['compared_to_empty'])
    return int(bool(failures))


if __name__=='__main__':
    try:
        result=main()
    except BaseException:
        write(OUT/'failure.json',dict(details=traceback.format_exc()))
        raise
    raise SystemExit(result)
