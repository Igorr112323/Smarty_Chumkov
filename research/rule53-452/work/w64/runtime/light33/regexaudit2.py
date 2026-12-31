from pathlib import Path
import sys,math,textwrap,ast,json,zlib,zipfile,struct
HERE=Path(__file__).resolve().parent
HOME=HERE.parent
W=HOME.parent
sys.path[:0]=[str(HOME),str(HERE),str(HOME/'light28')]
import bundle64 as b, pack as earlier,codec64
from codec64 import exact_json
from budget128 import task_limits,local_env
usage=task_limits()
from itertools import zip_longest
from collections import Counter
raw=zlib.decompress((HERE/'template/runtime64.z').read_bytes())
n,=struct.unpack_from('<I',raw)
v,key,bind=json.loads(raw[4:4+n])
rest=raw[4+n:];words=struct.unpack('<'+'I'*(len(rest)//4),rest)
twins=[];reduced=[]
for i,f,fo,g,names,ix,start,n,m in key:
   assert start%4==0;start//=4
   x=words[start:start+n];y=words[start+n:start+n+m]
   if n!=m:print('mismatch',i,n,m)
   reduced.append([i,f,fo,g,names,ix,len(twins),n,m])
   twins.extend(zip_longest(x,y,fillvalue=0))
counts=Counter(twins)
h=list(counts)
scores=sorted(h,key=lambda x:-counts[x])
print('positions, distinct, differing, low freq',len(twins),len(counts),sum(x!=y for x,y in twins),sum(counts[k] for k in scores[256:]))
for typ in ['natural','frequency','ascii+extras','planar','utf8','paired16','indices']:
    order=h if typ=='natural' else sorted(h) if typ in ('ascii+extras','paired16') else scores
    ranks=dict(zip(order,range(len(order))))
    seq=[ranks[k] for k in twins]
    lead=json.dumps([v,reduced,bind],ensure_ascii=False,separators=(',',':')).encode()
    table=struct.pack('<'+'II'*len(order),*(i for p in order for i in p))
    if typ=='planar':
        data=bytes(n&255 for n in seq)+bytes(n>>8 for n in seq)
    elif typ in ('utf8','natural','frequency','ascii+extras'):data=''.join(map(chr,seq)).encode()
    elif typ=='indices':
        if max(seq)>510:continue
        data=bytes(min(n,255)for n in seq)+bytes((n-255)for n in seq if n>=255)
    else:data=struct.pack('<'+'H'*len(seq),*seq)
    print(typ, 'table-stream',len(zlib.compress(table,9)),len(zlib.compress(data,9)), 'full',len(zlib.compress(lead+table+data,9)))
print('values',len(lead),len(zlib.compress(lead,9)))
print('largest',[(i,len(str(v[i])),type(v[i]).__name__,str(v[i])[:45]) for i in sorted(range(len(v)),key=lambda j:-len(str(v[j])))[:16]])
print('regs len',sum(len(v[i])for i,*_ in key))
print('doc',[(node.name,len(ast.get_docstring(node)))for node in ast.walk(ast.parse((HERE/'template/product.py').read_text('utf8')))if isinstance(node,(ast.FunctionDef,ast.ClassDef)) and ast.get_docstring(node)])
print(usage())
