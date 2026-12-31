"""Inspect only permitted numerical layouts, never print a lexical or fitted value."""
from pathlib import Path
import hashlib,json,zlib,struct,sys,collections,os
HERE=Path(__file__).resolve().parent
assert HERE==Path('F:/Smarty_Chumkov_work/work/w65/bitpack')
assert Path(os.environ['TEMP'])==HERE/'scratch'
U=HERE.parent
def sha(x): return hashlib.sha256(x).hexdigest()
def signature(x,depth=0):
 if type(x) is dict:
  return ('dict',len(x),{k:signature(x[k],depth+1) for k in x if k in ('b','mu','sd','w','terms','vocab','style','weights','features','bias','labels') and depth<3})
 if type(x) is list:
  return ('list',len(x),dict(collections.Counter(type(y).__name__ for y in x)),signature(x[0],depth+1) if x else '-')
 return type(x).__name__
def walk(x,depth=0):
 if isinstance(x,dict) and depth<3:
  for k,v in x.items():
   if k=='style': print('style_paths',depth+1,signature(v))
   if isinstance(v,dict): walk(v,depth+1)
def read(p): return json.loads(p.read_bytes())
def source():
 check=U/'smaller/a1/complete.json'
 assert sha(check.read_bytes())=='001ab25327d56293f9d5fece55e35bdd38e812835b1b227cf1ea4f907bf4df00'
 proof=read(U/'refit/first/full/complete.json')
 b=(U/'refit/first/full/base.z').read_bytes()
 rb=zlib.decompress(b)
 data=json.loads(rb)
 print('binding',[(k,v==sha(b),v==sha(rb)) for k,v in proof.items() if k in ('activated','model','exported','prefit','design','reg')])
 print('base',signature(data))
 if type(data) is dict:
  print('base_layout',[(k if k in ('style','model','answer','share','fast','d1','style65') else '#',type(v).__name__,len(v) if isinstance(v,(list,dict,bytes,str)) else None) for k,v in data.items()][:20])
 walk(data)
 if 'style' in data:
  s=data['style']
  print('style_type',type(s).__name__)
  if isinstance(s,dict):
   print('fields',[(k if k in ('b','mu','sd','w','terms','vocab','words','style','features','key','v','coef','t','n','token','tf') else '#',signature(v)) for k,v in s.items()][:12])
   for v in s.values():
    if isinstance(v,list) and v and type(v[0]) is str:
     print('vocab stats',len(v),len(set(v)),len(''.join(v).encode()),sum(not all(ord(c)<65280 for c in y) for y in v),
           sum(ord(c)>1279 for y in v for c in y))
 af=read(U/'afit/a1/full/complete.json')
 pay=(U/'afit/a1/full/weights.z').read_bytes()
 assert sha(pay)==af['weights']
 raw=zlib.decompress(pay)
 assert sha(raw)==af['uncompressed']
 tag,n,k,nt=struct.unpack_from('<4sHHH',raw)
 assert tag==b'R65A' and nt==192
 offset=10+24*k
 total=0; leaf=0; sizes=set();colcount=collections.Counter();cuts=set();block=set();rset=set();hist=collections.Counter()
 for i in range(nt):
  sz=struct.unpack_from('<H',raw,offset)[0];offset+=2;sizes.add(sz)
  for j in range(sz):
   col,left,right=struct.unpack_from('<BBB',raw,offset); offset+=3;total+=1
   if col==255:
    leaf+=1;rset.add(left+right*256)
   else:
    hist['left-index']+=int(j+1==left)
    hist['right-paired']+=int(left+1==right)
    hist['left-idx+right-zero']+=int(j+1==left and right==0)
    colcount[col]+=1;cuts.add(raw[offset:offset+8]);block.add((col,raw[offset:offset+8]));offset+=8
 assert offset==len(raw)
 print('forest',dict(dim=n,params=k,nt=nt,nodes=total,leaves=leaf,sizes=len(sizes),features=len(colcount),cuts=len(cuts),percol=len(block),usedrefs=len(rset),child_shape=hist))
if __name__=='__main__': source()
