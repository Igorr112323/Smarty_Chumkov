"""Static subset of tests/test_api.py: inspect literals only. Never execute a test or open a URL."""
from pathlib import Path
import ast, hashlib

TEST_SHA='b4afa4c8a6e0dfeb066934a2ecef237349249441b4533b75c985cf304400bff7'

def check(script,page):
    payload=Path(script).read_bytes()
    assert hashlib.sha256(payload).hexdigest()==TEST_SHA
    test,=[x for x in ast.parse(payload).body if isinstance(x,ast.FunctionDef) and x.name=='test_root_serves_local_ui']
    loop,=[x for x in test.body if isinstance(x,ast.Try)]
    refs=[x for x in loop.body if isinstance(x,ast.Assert)]
    assert len(refs)==10 and sum(isinstance(x,ast.Assert) for x in ast.walk(test))==11
    def leaf(t):
        assert isinstance(t,ast.Compare) and len(t.ops)==len(t.comparators)==1
        assert isinstance(t.comparators[0],ast.Name) and t.comparators[0].id=='page'
        assert isinstance(t.ops[0],(ast.In,ast.NotIn))
        s=ast.literal_eval(t.left)
        assert type(s)==str
        present=isinstance(t.ops[0],ast.In)
        return {'text':s,'required':present,'ok':(s in page)==present}
    checks=[]
    for assertion in refs:
        expr=assertion.test
        if isinstance(expr,ast.BoolOp):
            assert isinstance(expr.op,ast.And)
            leaves=[leaf(t) for t in expr.values]
        else:
            leaves=[leaf(expr)]
        checks.append({'line':assertion.lineno,'ok':all(item['ok'] for item in leaves),'conditions':leaves})
    assert sum(len(group['conditions']) for group in checks)==11
    return dict(source=TEST_SHA,scope='10 literal assertions only, no HTTP status or headers, no test execution',
                passed=sum(int(r['ok']) for r in checks),checks=checks)
