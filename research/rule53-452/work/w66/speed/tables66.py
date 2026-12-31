"""Build regular expression tables. Isolated local compiler, no imports from the package."""
import ast, hashlib, json, pathlib, re, sys, _sre, struct

HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parent/'origin'
BASE='aa3c39077a47cb7afc2863575370ff299808eb98fa85e214e471c08b15964bbb'
UNITS='evidence34 facts65 resolve65b lean_terms65 lean_body65'.split()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def origin():
    raw=(ROOT.parent/'origin.json').read_bytes()
    if sha(raw)!=BASE:raise ValueError('source inventory')
    names=json.loads(raw)['files']
    if len(names)!=136:raise ValueError('members')
    result={}
    for key,digest in names.items():
        data=(ROOT/key).read_bytes()
        if sha(data)!=digest:raise ValueError(key)
        result[key]=data
    return result

def constant(expr, env):
    if isinstance(expr,ast.Constant) and isinstance(expr.value,str):return expr.value
    if isinstance(expr,ast.Name):return env[expr.id]
    if isinstance(expr,ast.BinOp) and isinstance(expr.op,ast.Add):
        return constant(expr.left,env)+constant(expr.right,env)
    raise ValueError(ast.unparse(expr))

def occurrences(source):
    unit=ast.parse(source)
    env={}
    for item in ast.walk(unit):
        if isinstance(item,ast.Assign) and isinstance(item.value,ast.Constant) and isinstance(item.value.value,str):
            if len(item.targets)==1 and isinstance(item.targets[0],ast.Name):
                k=item.targets[0].id
                if k in ('prefix','START','META','RISK','AVOID','_UNCLEAR','_TOKEN'):
                    if k in env:raise ValueError(k)
                    env[k]=item.value.value
    calls=[]
    for item in ast.walk(unit):
        if not isinstance(item,ast.Call):continue
        n=item.func
        if not isinstance(n,ast.Attribute) or not isinstance(n.value,ast.Name) or n.value.id!='re':continue
        op=n.attr
        if op not in ('compile','search','fullmatch','match','finditer','findall','split','sub'):continue
        try:pattern=constant(item.args[0],env)
        except KeyError as ex:
            if ex.args[0]!='target':raise
            continue  # Dynamic measurement
        flags=0
        args=item.args[1:]
        if args and ast.unparse(args[-1])=='re.I':
            args=args[:-1]
            flags=int(re.I)
        if item.keywords or len(args)!={'compile':0,'sub':2}.get(op,1):raise ValueError(ast.unparse(item))
        calls.append((item,op,pattern,flags,args))
    return sorted(calls,key=lambda t:(t[0].lineno,t[0].col_offset))

def compile_table(pattern,flags):
    if sys.version_info[:3]==(3,10,11):
        import sre_compile as compiler, sre_parse as parser
    elif sys.version_info[:3]==(3,12,14):
        from re import _compiler as compiler, _parser as parser
    else:raise ValueError('compiler version')
    obj=parser.parse(pattern,flags)
    words=list(map(int,compiler._code(obj,flags)))
    standard=re.compile(pattern,flags)
    if standard.groupindex: raise ValueError('named groups')
    meta=[int(standard.flags),standard.groups]
    generated=_sre.compile(pattern,meta[0],words,meta[1],{},(None,)*(1+meta[1]))
    assert generated==standard
    return meta,words

def make():
    assert sys.implementation.name=='cpython' and sys.flags.isolated and _sre.CODESIZE==4 and sys.byteorder=='little'
    files=origin()
    tag=str(sys.version_info.minor)
    out={'magic':_sre.MAGIC,'tag':tag,'rows':{}}
    for module in UNITS:
        raw=files[f'spanver/{module}.py'].decode()
        out['rows'][module]=[compile_table(p,f) for _,_,p,f,_ in occurrences(raw)]
    raw=files['spanver/entry63.py'].decode()
    original=ast.literal_eval(raw.splitlines()[3].split('=',1)[1])
    for flags,(pattern,combined,words,groups,idx,rev) in original:
        ref=compile_table(pattern,flags)
        if tag=='10':assert ref==([combined,groups],words) and idx=={} and rev==[None]*(groups+1)
        out['rows'].setdefault('entry63',[]).append(ref)
    data=json.dumps(out,sort_keys=True,separators=(',',':')).encode()
    with (HERE/('regex3'+tag+'.json')).open('xb') as fp:fp.write(data)
    print(tag,sha(data),len(data),{k:len(v) for k,v in out['rows'].items()})

if __name__=='__main__':make()