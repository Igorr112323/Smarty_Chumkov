"""Portable signed integer forest container. Exact typed JSON on public decode, no executable data."""
from pathlib import Path
import struct,sys,json,zlib
HOME=Path(__file__).resolve().parent
sys.path.insert(0,str(HOME))
from codec64 import exact_json
PLAN='b8be9e4360e2f02e923c57ea2ea87018bffb5520d46f09fb7981a46c6942092d'
MAGIC=b'SV64\x03'

def _block64(forest):
    if type(forest) is not list or len(forest)!=2:return
    base,trees=forest
    if type(base) is not list or not base or type(trees) is not list or not trees:return
    stride=max(3,1+len(base))
    if stride>64:return
    words=[]
    starts=[]
    for tree in trees:
        if type(tree) is not list or not tree:return
        starts.append(len(words))
        for i,row in enumerate(tree):
            if type(row) is not list or not row or not all(type(k) is int and -(1<<31)<=k<(1<<31) for k in row):return
            if row[0]>=0:
                if len(row)!=3 or not i+1<=row[2]<len(tree):return
            elif len(row)!=1+len(base):return
            words.extend(row)
            words.extend([0]*(stride-len(row)))
    data=struct.pack('<%di'%len(words),*words)
    return [base,stride,starts,len(data)],data

def _forest64(raw,full,portable=False):
    if not raw.startswith(b'SV64\x03'):return json.loads(raw)
    import struct,sys
    if len(raw)<13:raise ValueError('Missing forest directory')
    n=struct.unpack_from('<Q',raw,5)[0]
    if n>len(raw)-13:raise ValueError('Short forest directory')
    pos=13+n
    pair=json.loads(raw[13:pos])
    if type(pair) is not list or len(pair)!=2:raise ValueError('Invalid forest directory')
    cfg,records=pair
    if type(cfg) is not dict or type(records) is not list:raise ValueError('Invalid forest envelope')
    for row in records:
        if type(row) is not list or len(row)!=5:raise ValueError('Invalid forest shape')
        path,base,stride,starts,length=row
        if (type(path) is not list or len(path) not in (2,4) or not all(type(k) is str for k in path)
                or path[-1] not in ('response','action') or type(base) is not list or not base
                or type(stride) is not int or stride!=max(3,len(base)+1) or stride>64
                or type(length) is not int or length<=0 or length% (4*stride) or length>len(raw)-pos
                or type(starts) is not list or not starts or starts[0]!=0):
            raise ValueError('Invalid forest dimensions')
        target=cfg.get('model')
        for key in path[:-1]:
            if type(target) is not dict or key not in target:raise ValueError('Invalid forest path')
            target=target[key]
        if type(target) is not dict or path[-1] not in target or target[path[-1]] is not None:
            raise ValueError('Unexpected forest destination')
        data=memoryview(raw)[pos:pos+length]
        pos+=length
        if not portable and sys.byteorder=='little' and struct.calcsize('i')==4:
            source=data.cast('i')
        else:source=struct.unpack('<%di'%(length//4),data)
        if full:
            trees=[]
            for j,start in enumerate(starts):
                stop=starts[j+1] if j+1<len(starts) else len(source)
                if type(start) is not int or type(stop) is not int or not 0<=start<stop<=len(source) or start%stride or stop%stride:
                    raise ValueError('Invalid tree boundary')
                tree=[]
                for idx in range(start,stop,stride):
                    end=idx+(len(base)+1 if source[idx]<0 else 3)
                    if source[idx]>=0 and not idx+stride<=start+source[idx+2]*stride<stop:
                        raise ValueError('Invalid branch')
                    if any(source[end:idx+stride]):raise ValueError('Bad padding')
                    tree.append(list(source[idx:end]))
                trees.append(tree)
            result=[base,trees]
        else:
            # Only the SHA-256 verified local model uses this representation.
            result=(base,starts,source,stride)
        target[path[-1]]=result
    if pos!=len(raw):raise ValueError('Unexpected forest content')
    return cfg

def encode(cfg):
    plain=exact_json(cfg)
    copy=json.loads(plain)
    model=copy['model']
    locations=[]
    if 'a' in model:locations.append((['a'],model['a']))
    if 'c' in model:
        for key,head in model['c']['heads'].items():locations.append((['c','heads',key],head))
    records=[]
    segments=[]
    for prefix,obj in locations:
        for key in ('response','action'):
            segment=_block64(obj.get(key))
            if segment is None:continue
            (base,stride,starts,length),data=segment
            records.append([prefix+[key],base,stride,starts,length])
            segments.append(data)
            obj[key]=None
    if not records:raise ValueError('No packable integer forests')
    header=exact_json([copy,records])
    raw=b''.join([MAGIC,struct.pack('<Q',len(header)),header,*segments])
    payload=zlib.compress(raw,9)
    if zlib.decompress(payload)!=raw:raise ValueError('Byte corruption')
    for portable in (False,True):
        if exact_json(_forest64(raw,True,portable))!=plain:raise ValueError('JSON structure changed')
    return plain,raw,payload

PACKED_BRANCH=r'''    if len(ensemble)==4:
        base,starts,data,stride=ensemble
        out=base.copy()
        for first in starts:
            j=first
            while data[j]>=0:
                j=j+stride if x[data[j]]<=data[j+1] else first+stride*data[j+2]
            for k in range(len(out)):out[k]+=data[j+1+k]
        return tuple(z/1000000. for z in out)
'''
def attach(source):
    text=source.decode('utf8')
    marker='def _tree(ensemble,x):\n'
    if text.count(marker)!=1:raise ValueError('One shared tree expected')
    return text.replace(marker,marker+PACKED_BRANCH).encode('utf8')
def loader(source):
    helper=Path(__file__).read_text('utf8')
    helper=helper[helper.index('def _forest64('):helper.index('def encode(')]
    for a,b in [('json.loads(zlib.decompress(payload))','_forest64(zlib.decompress(payload),True)'),
                ('_check_config(json.loads(raw))','_check_config(_forest64(raw,False))')]:
        if source.count(a)!=1:raise ValueError('Wrong decoder version')
        source=source.replace(a,b)
    return source.replace('model64.json.z','model64.int.z')+'\n'+helper
def selfcheck(sample):
    original,raw,payload=encode(sample)
    for other in (False,True):
        cfg=_forest64(raw,False,other)
        assert len(cfg['model']['a']['response'])==4
        assert len(cfg['model']['c']['heads']['0']['action'])==4
    for bad in (raw[:7],raw[:13],raw[1:],raw[:-1],raw+b'?'):
        try:_forest64(bad,True)
        except ValueError:pass
        else:raise AssertionError('Damaged container accepted')
    return {'bytes':len(payload),'raw':len(raw),'json':len(original),'damaged_rejected':5}
