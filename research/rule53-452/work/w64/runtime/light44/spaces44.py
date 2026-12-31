"""L44. Reversible, token-preserving removal of spaces at build time only."""
from pathlib import Path
import ast,base64,hashlib,io,json,subprocess,tokenize,sys,zlib,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from bundle64 import sha,CPYTHONS
from budget128 import local_env

def tokens(s):
    return list(tokenize.generate_tokens(io.StringIO(s).readline))
def identity(s):
    return [(t.type,''if t.type==tokenize.INDENT else t.string)for t in tokens(s)]
def compile_same(a,b,name):
    command="""import sys,hashlib,marshal
a,b=sys.stdin.buffer.read().split(b'\\0')
def image(raw):
    co=compile(raw,sys.argv[1],'exec',dont_inherit=True,optimize=0)
    return hashlib.sha256(marshal.dumps(co,2)).hexdigest()
print(image(a),image(b))"""
    results={}
    for version,py in CPYTHONS.items():
        flags=['-X','no_debug_ranges']if version=='3.12.14'else []
        w=subprocess.run([str(py),'-I','-S','-B','-X','utf8',*flags,'-c',command,name],input=a+b'\0'+b,
            cwd=HERE,env=local_env(HERE/'scratch'),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=540)
        if w.returncode or w.stderr:raise ValueError(('compile check failed',version,w.stderr.decode('utf8','replace')[:1200]))
        left,right=w.stdout.decode('ascii').split()
        results[version]=[left,right]
    return results
def recover(compacted,record):
    assert sha(compacted)==record['result']
    if not record['applied']:
        assert record['source']==record['result']
        return compacted
    code=compacted.decode('utf-8')
    fields=zlib.decompress(base64.b64decode(record['positions'],validate=True))
    assert len(fields)==8*record['gaps']
    cursor=0;parts=[]
    for offset,n in struct.iter_unpack('<II',fields):
        assert cursor<=offset<=len(code)and n>0
        parts.extend([code[cursor:offset],' '*n])
        cursor=offset
    parts.append(code[cursor:])
    original=''.join(parts).encode('utf-8')
    assert sha(original)==record['source']
    return original
def compact(raw,name):
    src=raw.decode('utf-8')
    lines=[s+'\n'for s in src[:-1].split('\n')]
    assert '\r'not in src and lines and src.endswith('\n')
    # These names are external anchors for the release controller.
    protected=('NAME = ','MODEL_SHA = ','NUMERIC_SHA = ','CALIBRATION_SHA = ','LONG = ','ROUTE_LIMITS = ','ACTIVE_VERSION = ')
    skip={i for i,v in enumerate(lines,1)if v.startswith(protected)}
    pool=tokens(src)
    for t in pool:
        if t.end[0]!=t.start[0]:skip.update(range(t.start[0],t.end[0]+1))
    gaps=[]
    offsets=[0]
    for line in lines:offsets.append(offsets[-1]+len(line))
    for i,line in enumerate(lines,1):
        if i in skip:continue
        n=len(line)-len(line.lstrip(' '))
        if n and not n%4:gaps.append((offsets[i-1],n-n//4))
    prior=None
    for t in pool:
        if t.type in (tokenize.INDENT,tokenize.DEDENT,tokenize.COMMENT,tokenize.NEWLINE,tokenize.NL,tokenize.ENDMARKER):
            prior=None
            continue
        row,pos=t.start
        if row not in skip and prior and prior.end[0]==row:
            begin=prior.end[1]
            if pos>begin and lines[row-1][begin:pos]==' '*(pos-begin):
                # Preserve all gaps between names, numbers and strings and adjacent operator pairs.
                if (prior.type==tokenize.OP)!=(t.type==tokenize.OP) or (prior.string in ',:([{'or t.string in ',:)]}'):
                    if prior.string!='.'and t.string!='.':gaps.append((offsets[row-1]+begin,pos-begin))
        prior=t
    parts=[];field=bytearray()
    cursor=lost=0
    for start,size in sorted(gaps):
        assert start>=cursor and size>0 and src[start:start+size]==' '*size
        parts.append(src[cursor:start])
        field.extend(struct.pack('<II',start-lost,size))
        lost+=size
        cursor=start+size
    parts.append(src[cursor:])
    target=''.join(parts)
    metrics=dict(source=sha(raw),candidate=sha(target.encode()),lines=len(lines),removed=lost,gaps=len(gaps))
    reason=None
    try:
        if identity(target)!=identity(src):reason='token mismatch'
        elif ast.dump(ast.parse(src))!=ast.dump(ast.parse(target)):reason='AST mismatch'
    except (SyntaxError,IndentationError,tokenize.TokenError):
        reason='lexical mismatch'
    if not reason:
        checks=compile_same(raw,target.encode(),name)
        metrics['compiled']=checks
        if any(a!=b for a,b in checks.values()):reason='compiled forms differ'
    if reason:
        return raw,dict(metrics,applied=False,reason=reason,result=sha(raw))
    fresh=target.encode('utf-8')
    record=dict(metrics,result=sha(fresh),applied=True,positions=base64.b64encode(zlib.compress(field,9)).decode('ascii'))
    assert recover(fresh,record)==raw
    return fresh,record
