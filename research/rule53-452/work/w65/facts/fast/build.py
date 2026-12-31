"""Reproducible source-to-source patch, no import or invocation of the product."""
import ast
import difflib
import hashlib
from pathlib import Path

RULE='3096bf9d2e0cc268733f8cbf0af89465077bed47fa1ce3930591769beb5a55d5'
CALLER='09762a90e790b6e4ac1f89ce501d4b5706418726570b85b3e8624e3e66a759c1'

def digest(b):
    return hashlib.sha256(b).hexdigest()


def replace(s,a,b):
    if s.count(a)!=1:
        raise ValueError('missing or repeated transformation')
    return s.replace(a,b)


def source(data):
    if digest(data)!=RULE:
        raise ValueError('unexpected rule revision')
    s=data.decode('utf8')
    s=replace(s,'return _evaluate(answer,document,False)','return prepare(document)(answer)')
    s=replace(s,'return _evaluate(answer,document,True) is True','return prepare(document)(answer,True)')
    start=s.index('def _evaluate(')
    stop=s.index('    months, loc',start)
    s=s[:start]+'''def prepare(document):
    """Return a single-request probe(answer, check=False), with no cross-request cache."""
    if not isinstance(document,str) or not 0<len(document)<=24000:
        return lambda answer,check=False: False if check else None
'''+s[stop:]
    start=s.index('    try:\n        requested = list(statements(answer))')
    stop=s.index('        output = []',start)
    s=s[:start]+'''    index = last = None

    def run(answer,check):
        nonlocal index,last
        if not isinstance(answer,str) or not 0<len(answer)<=2500:return None
        if last is None or answer!=last[0]:
            try:
                parsed = tuple(statements(answer))
            except ValueError:
                parsed = ()
            last = answer,parsed
        requested = last[1]
        if not requested:return None
        if index is None:
            groups,counts = {},{}
            try:
                for key,row in statements(document):
                    counts[key] = counts.get(key,0)+1
                    groups.setdefault(key,{}).setdefault(facts(row),row)
            except ValueError:
                groups,counts = {},{}
            index = groups,counts
        groups,counts = index
        if check:
            if sum(counts.get(k,0) for k,_ in requested)>4096:return False
            return any(collision(row,groups[k].values()) for k,row in requested if k in groups)
        chosen = {}
        for key,_ in requested:
            variants = groups.get(key)
            if not variants or len(variants)!=1:return None
            chosen[key] = next(iter(variants.values()))
'''+s[stop:]
    s=replace(s,'''        return tuple(output)
    except ValueError:
        return None
''','''        return tuple(output)

    def probe(answer,check=False):
        try:
            value = run(answer,check)
        except ValueError:
            value = None
        return (value is True) if check else value
    return probe
''')
    ast.parse(s)
    return s.encode('utf8')


def patch(data):
    """Return caller bytes only. No files are opened, imported or changed."""
    if digest(data)!=CALLER:
        raise ValueError('unexpected caller revision')
    s=data.decode('utf8')
    s=replace(s,'    verified=facts65.evidence(answer,document)',
              '    probe=facts65.prepare(document)\n    verified=probe(answer)')
    s=replace(s,'    if facts65.conflict(answer,document):return direct',
              '    if probe(answer,True):return direct')
    s=replace(s,'        changes=None if len(left)==1 else facts65.evidence(t,document)',
              '        changes=None if len(left)==1 else probe(t)')
    ast.parse(s)
    return s.encode('utf8')


if __name__=='__main__':
    root=Path(__file__).resolve().parent
    assert root==Path('F:/Smarty_Chumkov_work/work/w65/facts/fast')
    src=(root.parent/'r3/b/facts65.py').read_bytes()
    old=(root.parent.parent/'clauses/resolve65b.py').read_bytes()
    new=patch(old)
    rule=source(src)
    diff=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
        fromfile='clauses/resolve65b.py',tofile='preview/resolve65b.py')).encode('utf8')
    for name,data in [('facts65.py',rule),('preview.diff',diff)]:
        with (root/name).open('xb')as f:f.write(data)
        print(name,len(data),digest(data))
    print('preview only',len(new),digest(new))
