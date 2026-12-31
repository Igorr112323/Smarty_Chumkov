from pathlib import Path
import sys,inspect
sys.path.insert(0,str(Path.cwd()))
import check3 as c
def fetch(path,files):
 c.g.isolate(path,files)
 from spanver import evidence34,feat65,lean_terms65,product,rule53
 allnames={}
 for m in (evidence34,feat65,lean_terms65,product,rule53):
  src=sorted(getattr(m,'__all__',[x for x in vars(m) if not x.startswith('_')]))
  for k in src:
   x=getattr(m,k)
   allnames[m.__name__+'.'+k]=[str(inspect.signature(x)),getattr(x,'__doc__',None)] if getattr(x,'__module__','')==m.__name__ and callable(x) else None
 c.g.clear_app()
 sys.path.remove(str(path))
 return allnames
a,b=fetch(c.g.PREV,c.files),fetch(c.ROOT,c.out)
print('added removed',sorted(set(a)^set(b)))
print({k:[a[k][0],b[k][0],a[k][1]==b[k][1]]for k in a if a.get(k)!=b.get(k) and a[k] and b[k]})
