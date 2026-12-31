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
with zipfile.ZipFile(earlier.P6/b.PACKED) as zz:
    for row in sorted(zz.infolist(),key=lambda row:-row.compress_size)[:15]:
        print(row.filename,row.file_size,row.compress_size)
    for name in ('product.py','plugin64.py','runtime64.z','__init__.py','module.py','README.txt'):
        b.write(HERE/'template'/name,zz.read('spanver/'+name if name!='README.txt' else name))
    raw=zlib.decompress(zz.read('spanver/runtime64.z'))
    n,=struct.unpack_from('<I',raw)
    print('raw',len(raw),n)
    head=json.loads(raw[4:4+n])
    print('head',type(head),[len(v) for v in head]);print(str(head[1][:1])[:500])
    rest=raw[4+n:]
    print('size head, body',len(zlib.compress(raw[:4+n],9)),len(zlib.compress(rest,9)))
    words=struct.unpack('<'+'I'*(len(rest)//4),rest)
    print('body',len(words),len(set(words)),max(words),sum(v>65535 for v in words),sum(v>255 for v in words))
    for i in [1,2,4,8,16]:
        print('plane',i,len(zlib.compress(raw[:4+n]+b''.join(rest[j::i] for j in range(i)),9)))
m=json.loads((W/'xgd/models/XGD-523.json').read_bytes())
mu,sc,plus,minus=m['xz'][1]
for isgd,c,s,weights in [(True,.25,1,plus),(True,.25,-1,minus),(False,.85,-1,minus)]:
    row=[s*c*(a+.1*b+.1*d+.2*e+.1*f if isgd else a)for a,b,d,e,f in zip(*weights)]
    print('XGD',isgd,'s',s,'offset at zero',row[-1],'full radius',3*sum(map(abs,row[:-1])))
    print('blocks',[(a,h,3*sum(map(abs,row[a:h]))) for a,h in [(0,16),(16,28),(28,32),(32,40),(40,52)]])
    print('dominant',sorted(((round(abs(v),5),j,round(mu[j]/4096,4),round(sc[j]*4096,4))for j,v in enumerate(row[:-1])),reverse=True)[:7])
for folder in ['xgd/core','xga/core','xz/transport']:
    path=W/folder/'spanver'
    print(folder,{p.name:b.shafile(p) for p in path.glob('*.py') if p.stem[:2]=='xg'})
print('usage',usage())
