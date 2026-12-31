"""Verified, read-only consistency check before collection. No product or timing invocation."""
import hashlib,sys
from pathlib import Path
p=Path(__file__).resolve().parent
assert __debug__ and sys.flags.no_site and sys.dont_write_bytecode and sys.flags.isolated
assert p==Path('F:/Smarty_Chumkov_work/work/w66/report')
versions={'66':'88b0a55110fa2c9e9c0728b602d735afc39eed46d5a86865ec875c73e57d2321','452':'f84c10628c4760dddd71385852d7611390960052aeffea21a48df013645a3965'}
num,mode,s1,s2,s3=sys.argv[1:]
src=p/('assurance'+num+'.py')
data=src.read_bytes()
assert hashlib.sha256(data).hexdigest()==versions[num] and src.resolve()==src
ns={'__name__':'assurance'+num,'__file__':str(src)}
exec(compile(data,str(src),'exec'),ns)
q,rec,nat,files=ns['release'](s1,'ok')
arg={'approval':s1,'author':s2,'mixtures':s3}
doc={k:ns['obj'](ns['A']/files[k],v)for k,v in arg.items()}
out=ns['rehearsed'](arg,doc,files)
profile=ns['mixture'](doc['mixtures'])
assert mode=='technical'and len(profile)==24
print(num,'Preflight',len(out['author_counts']),len(out['author']),len(profile))
