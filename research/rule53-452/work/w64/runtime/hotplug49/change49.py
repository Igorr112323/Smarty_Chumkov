"""Pure build transform from the pinned one-space L47 plugin to HP49."""
import hashlib

SOURCE_SHA256 = '18fa79055cb9145b18081a27c364111cfc6b477cea32659e2c81f11492d19de3'


def transform(source: str) -> str:
    """Return the replacement module as UTF-8-compatible, LF-delimited Python."""
    if hashlib.sha256(source.encode('utf-8')).hexdigest() != SOURCE_SHA256:
        raise ValueError('HP49 requires the original L47/standard/app/spanver/plugin64.py')

    def region(start, stop, body):
        nonlocal source
        lo = source.index(start)
        hi = source.index(stop, lo + len(start))
        source = source[:lo] + body + source[hi:]

    def replace(before, after):
        nonlocal source
        if source.count(before) != 1:
            raise ValueError('Unexpected HP49 anchor ' + before)
        source = source.replace(before, after)

    # Every residue class of offsets uses unpack_from once. The left edge of
    # a prefix and a full tag agrees. Zeroes beyond the last tag are discarded.
    region('_series36=', '_prefix36=', '''from struct import Struct
from bisect import bisect_left,bisect_right
def _blocks49(data,n,w,z):
 k=(n+w-1)//w
 read=Struct((str(w)+'s')*k).unpack_from
 out=[None]*(k*w)
 for i in range(w):out[i::w]=read(data,z+i)
 del out[n:]
 return out
''')
    region(' data=_series36.', 'def _transfer33', r''' n=len(raw)
 raw=b'\0'*9+raw+b'\0'*18
 out=[]
 for w in(3,6,10):
  tags=tuple(_blocks49(raw,n,w,10-w))
  out.append((tags,Counter(_blocks49(raw,n,w-1,10-w)),Counter(tags)))
 return out
''')
    # A cell belongs to exactly one last byte. If neither input contains the
    # shorter prefix, no left extension can occur. A cell has just one absent
    # successor at the next smoothing level. Keep the two original multiply /
    # divide operations. Use the last slot for the terminal direct gain only
    # when no successor will be needed. Nothing persists beyond the call.
    region(' prev={bytes((u,)):', '  rows=list(map(', ''' prev={bytes((u,)):[x,x,0.,0.,1,None]for u,x in prob.items()}
 for i,nk in enumerate((6.,3.,1.5)):
  _,a,b=grams[raw][i]
  _,c,d=grams[src[1]][i]
  keys,_,units=grams[tgt][i]
  table={}
  final=i==2 and not reverse
  for unit in units:
   old=prev[unit[-width:]]
   if old[4]:
    context=unit[:-1]
    l=a.get(context,0)
    r=c.get(context,0)
   else:l=r=0
   seen=l or r
   if not seen and old[5]is not None:
    table[unit]=old[5]
    continue
   x=((b.get(unit,0)if l else 0)+nk*old[0])/(l+nk)
   y=((d.get(unit,0)if r else 0)+nk*old[1])/(r+nk)
   px=log(x)
   val=[x,y,px-(px if x==y else log(y)),-px,seen,log(x/prob[unit[-1]])if final else None]
   table[unit]=val
   if not seen:old[5]=val
''')
    region(' factors={k:log(', '   _mean33(list(map(abs,delta)))', ''' gain=list(map(itemgetter(5),rows))
 return(*means,*shift,*dev,_dev33(gain),_dev33(length,means[-1]),*signs,
''')
    replace('def _dev33(x):\n m=_mean33(x)', 'def _dev33(x,m=None):\n if m is None:m=_mean33(x)')
    replace('dev.append(_dev33(delta))','dev.append(_dev33(delta,shift[-1]))')
    replace('  means.append(-math.fsum(map(log,p))/len(p))\n return means,[-log(x)for x in p]',
            '  logs=list(map(log,p))\n  means.append(-math.fsum(logs)/len(p))\n return means,[-x for x in logs]')
    replace(' extra=(*reverse,', ' avg=_mean33(diff)\n extra=(*reverse,')
    replace('_mean33(diff),_dev33(diff)', 'avg,_dev33(diff,avg)')

    # Every directed source pair appears once in the monotonically indexed
    # neighborhood. The bit contributes to two windows, with different
    # content predicates. At most six binary operands, hence exact sums.
    replace('skip.update((earlier,key)for earlier in prev)', 'skip.update(zip(prev,repeat(key)))')
    replace('  values=[]\n  for i,(form,key,_,content,number,_)', '''  edges=[0]*n;links=[0]*n;important=[0]*n;den=[0]*n
  for i,w in enumerate(words):
   for j in range(i+1,min(n,i+4)):
    pair=(w[1],words[j][1])
    m=pair not in skip
    links[i]+=m;links[j]+=m
    if i+1==j and pair not in adjacent:edges[i]+=1;edges[j]+=1
    if words[j][3]:important[i]+=m;den[i]+=1
    if w[3]:important[j]+=m;den[j]+=1
  values=[]
  for i,(form,key,_,content,number,_)''')
    region('   edges=[];links=[];', '   one=1./', '''   near=edges[i]/((i>0)+(i+1<n))if n>1 else 0.
   window=links[i]/(min(i,3)+min(n-i-1,3))if n>1 else 0.
   focus=important[i]/den[i]if den[i]else 0.
   size=min(1.,len(form)*.1)
''')
    replace('_average(important),content*one', 'focus,content*one')
    replace('min(1.,len(form)*.1),1./repeats[key],new*min(1.,len(form)*.1)',
            'size,1./repeats[key],new*size')
    replace('f.extend((v-u)/(y-x)for u,v in zip(prefix[x],prefix[y]))',
            'f.extend([(v-u)/(y-x)for u,v in zip(prefix[x],prefix[y])])')

    # Exact fsum on each original window. No rolling subtraction or
    # reassociation. For multiple spans, closed intervals cover x precisely
    # when starts <= x outnumber ends < x, including overlapping intervals.
    replace('def _summary38(', '''def _near49(v):
 n=len(v)
 if n<5:return[_mean33(v[max(0,i-2):i+3])for i in range(n)]
 f=math.fsum
 return[f(v[:3])/3,f(v[:4])/4,*[f(v[i:i+5])/5 for i in range(n-4)],f(v[-4:])/4,f(v[-3:])/3]
def _inside49(coords,spans):
 if not spans:return[]
 if len(spans)==1:
  a,b=spans[0]
  return[i for i,(x,y)in enumerate(coords)if a<=x<=b or a<=y<=b]
 s=sorted(a for a,b in spans if a<=b)
 e=sorted(b for a,b in spans if a<=b)
 return[i for i,(x,y)in enumerate(coords)if bisect_right(s,x)>bisect_left(e,x)or bisect_right(s,y)>bisect_left(e,y)]
def _summary38(''')
    replace('sum(row[k]for k in items)', 'sum(map(row.__getitem__,items))')
    replace('portion=[avg(product[max(0,i-2):i+3])for i in range(n)]','portion=_near49(product)')
    replace('near=[avg(xs[max(0,i-2):i+3])for i in range(n)]','near=_near49(xs)')
    replace("inside=[i for i,(l,r)in enumerate(b['coords'])if any(p<=l<=q or p<=r<=q for p,q in span)]",
            "inside=_inside49(b['coords'],span)")
    replace('w=sum(any(l<=x<=h or l<=y<=h for l,h in on)for x,y in coords)/len(coords)',
            'w=len(_inside49(coords,on))/len(coords)')
    return source
