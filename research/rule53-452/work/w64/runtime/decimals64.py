"""Portable numerical sections for SpanVer. No executable payloads and no optional dependencies."""
import json,math,struct,zlib,hashlib
PLAN='39d2aa0d7e36e0751c5cc066f91e4d4edee41c3ea606cd96d761a829a1423281'
MAGIC=b'SV64\x02'

def exact_json(value):
    return (json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n').encode('utf8')

SIZE_PLAN='8092b61169fdfa89ead0622ac4a462e54e7d529b43a8611cab4c92efd6efff26'
SCALE=100_000_000
def _scaled(v):
    return int(round(v*SCALE))
def _kind(value):
    if type(value) is float:
        if not math.isfinite(value):raise ValueError('Non-finite model value')
        if abs(value)<(1<<63)/SCALE:
            integer=_scaled(value)
            inverse=integer/SCALE
            if integer<1<<63 and integer>=-(1<<63) and struct.pack('<d',inverse)==struct.pack('<d',value):
                return _kind(integer).upper()
        return 'd'
    if type(value) is int:
        if -32768<=value<=32767:return 'h'
        if -(1<<31)<=value<(1<<31):return 'i'
        if -(1<<63)<=value<(1<<63):return 'q'
    return ''
def _row_type(row):
    if type(row) is not list or not 1<=len(row)<=64:return ''
    kinds=''.join(map(_kind,row))
    return kinds if len(kinds)==len(row) else ''
def _vector(values):
    if len(values)<24 or type(values[0]) not in (int,float):return
    kinds=set(map(_kind,values))
    if '' in kinds:return
    if kinds.issubset(set('HIQd')):
        kind=max(kinds,key='HIQd'.index)
        if kind!='d':values=[_scaled(v) for v in values]
    elif kinds.issubset(set('hiq')):kind=max(kinds,key='hiq'.index)
    else:return
    raw=struct.pack('<%d%s'%(len(values),kind.lower()),*values)
    return [0,kind,len(values)],raw

def _matrices(rows):
    if not rows or type(rows[0]) is not list or not rows[0]:return
    if type(rows[0][0]) is list:
        if not all(type(m) is list for m in rows):return
        counts=list(map(len,rows))
        rows=[row for m in rows for row in m]
    else:counts=len(rows)
    if len(rows)<8:return
    groups={}
    marks=bytearray()
    for row in rows:
        kind=_row_type(row)
        if not kind:return
        if kind not in groups:
            if len(groups)==64:return
            groups[kind]=(len(groups),struct.Struct('<'+kind.lower()),bytearray())
        key,shape,buf=groups[kind]
        marks.append(key)
        buf.extend(shape.pack(*(_scaled(v) if k in 'HIQ' else v for k,v in zip(kind,row))))
    desc=[[kind,len(buf)] for kind,(_,_,buf) in groups.items()]
    bins=[buf for _,_,buf in groups.values()]
    return [1,counts,desc],b''.join([marks,*bins])

def envelope(value):
    descriptors=[]
    segments=[]
    def prepare(node,path):
        if type(node) is dict:
            if not all(type(k) is str for k in node):raise ValueError('JSON object keys must be strings')
            return {k:prepare(v,path+[k]) for k,v in node.items()}
        if type(node) is list:
            b=_vector(node) or _matrices(node)
            if b:
                descr,raw=b
                descriptors.append([path,*descr])
                segments.append(raw)
                return None
            return [prepare(x,path+[i]) for i,x in enumerate(node)]
        if node is not None and type(node) not in (str,int,float,bool):
            raise ValueError('Unsupported parameter type')
        return node
    if type(value) is not dict:raise ValueError('Expected a model object')
    structure=prepare(value,[])
    header=exact_json([structure,descriptors])
    return b''.join([MAGIC,struct.pack('<Q',len(header)),header,*segments])

def _unpack64(raw):
    """Read J, B or C from a local model. No operation here evaluates user text or loads Python objects."""
    if not raw.startswith((b'SV64\x01',b'SV64\x02')):
        if raw.startswith(b'SV64'):raise ValueError('Unknown model container')
        return json.loads(raw)
    import struct
    if len(raw)<13:raise ValueError('Missing directory')
    size=struct.unpack_from('<Q',raw,5)[0]
    if size>len(raw)-13:raise ValueError('Short directory')
    head=json.loads(raw[13:13+size])
    if type(head) is not list or len(head)!=2:raise ValueError('Invalid directory')
    cfg,blobs=head
    if type(cfg) is not dict or type(blobs) is not list:raise ValueError('Invalid root')
    buf=memoryview(raw)
    pos=13+size
    def take(length):
        nonlocal pos
        if type(length) is not int or length<0 or length>len(buf)-pos:
            raise ValueError('Invalid model section size')
        pos+=length
        return buf[pos-length:pos]
    for item in blobs:
        if type(item) is not list or len(item)!=4:raise ValueError('Invalid model section')
        path,opcode,info,meta=item
        if type(path) is not list or not path or type(opcode) is not int:
            raise ValueError('Invalid model path')
        dest=cfg
        for key in path:
            if (type(dest) is dict and type(key) is str and key in dest) or (
                type(dest) is list and type(key) is int and 0<=key<len(dest)):
                holder,slot,dest=dest,key,dest[key]
            else:raise ValueError('Unknown destination')
        if dest is not None:raise ValueError('Repeated destination')
        if opcode==0:
            if type(info) is not str or len(info)!=1 or info not in 'hiqdHIQ' or type(meta) is not int or meta<1:
                raise ValueError('Unexpected vector type')
            v=take(meta*struct.calcsize('<'+info.lower()))
            unpacked=struct.unpack('<%d%s'%(meta,info.lower()),v)
            holder[slot]=[k/100000000 for k in unpacked] if info in 'HIQ' else list(unpacked)
        elif opcode==1:
            if type(info) is list and all(type(i) is int and i>=0 for i in info):count=sum(info)
            elif type(info) is int and info>=0:count=info
            else:raise ValueError('Unexpected row counts')
            marks=take(count)
            if type(meta) is not list or not 1<=len(meta)<=64:raise ValueError('Bad shapes')
            streams=[]
            scaled=[]
            total=0
            for spec in meta:
                if type(spec) is not list or len(spec)!=2:raise ValueError('Bad shape')
                shape,nbytes=spec
                if type(shape) is not str or not 1<=len(shape)<=64 or any(t not in 'hiqdHIQ' for t in shape):
                    raise ValueError('Bad row type')
                view=take(nbytes)
                st=struct.Struct('<'+shape.lower())
                scaled.append(tuple(i for i,c in enumerate(shape) if c in 'HIQ'))
                if len(view)%st.size:raise ValueError('Short row')
                total+=len(view)//st.size
                streams.append(st.iter_unpack(view))
            if count!=total:raise ValueError('Unexpected number of rows')
            try:
                rows=[]
                for tag in marks:
                    row=list(next(streams[tag]))
                    for index in scaled[tag]:row[index]/=100000000
                    rows.append(row)
            except (StopIteration,IndexError):
                raise ValueError('Invalid row index') from None
            if type(info) is list:
                matrices=[]
                start=0
                for n in info:
                    matrices.append(rows[start:start+n])
                    start+=n
                holder[slot]=matrices
            else:holder[slot]=rows
        else:raise ValueError('Unknown section type')
    if pos!=len(buf):raise ValueError('Unexpected tail')
    return cfg

def encode(cfg,mode):
    j=exact_json(cfg)
    if mode=='C':raw=envelope(cfg)
    elif mode=='J':raw=j
    else:raise ValueError(mode)
    packed=zlib.compress(raw,9)
    if exact_json(_unpack64(zlib.decompress(packed)))!=j:
        raise ValueError('Model changed during packing')
    return j,raw,packed

def check_codec():
    src={'theta':[0.1,0.2,-0.25,0.3,-0.1,0.3,0.2,0.7,-0.4,0.4],
        'evidence':{'分':[-0.,-2.5e-27,.00001,1.7976931348623157e308]*10,'−':[0,1,-1,2**58]*21,
            'small':list(range(100)),'huge':[2**130,-2**140]*42,'bool':[False,True]*25},
        'arbitrary':[None,True,'русский',{'z':[0.0,-0.0]*66,'a':896}],
        'rows':[[1,0,1],[-1,0.1,-0.,1.0],[2147483648,3.,5.]]*12,
        'trees':[[[0,1,2],[-1,5.25],[-1,-0.]]*9,[],[[0,1,2],[-1,5.25],[-1,-0.]]*17]}
    src['decimal']=[1.0,0.0,0.00000001,-21.0,5000000.125,1234.12]*100
    src['negative_zero']=[-0.,0.,1.,3.]*80
    src['mixed']=[[1,-0.,0.00000013,2.0,3.125,1.52542343956169,1e290]]*55
    j,raw,packed=encode(src,'C')
    assert exact_json(_unpack64(j))==j==exact_json(_unpack64(raw))
    expected=json.loads(j)
    assert math.copysign(1,_unpack64(raw)['evidence']['分'][0])==-1.
    size=struct.unpack_from('<Q',raw,5)[0]
    head=json.loads(raw[13:13+size])
    bad=[b'SV64\x03',raw[:7],raw[:13],raw[:-1],raw+b'?',raw[:13+size]]
    for alter in ('path','opcode','shape','length','destination','overrun'):
        cfg,blobs=json.loads(raw[13:13+size])
        if alter=='path':blobs[0][0]=['bad']
        elif alter=='opcode':blobs[0][1]=7
        elif alter=='shape':blobs[-1][3][0][0]='99999x'
        elif alter=='length':blobs[0][3]=10**90
        elif alter=='destination':blobs.append(blobs[0])
        else:blobs[1][0]=['theta',-1]
        b=exact_json([cfg,blobs])
        bad.append(MAGIC+struct.pack('<Q',len(b))+b+raw[13+size:])
    for case in bad:
        try:_unpack64(case)
        except ValueError:pass
        else:raise AssertionError('Malformed model accepted')
    return dict(exact_sha=hashlib.sha256(j).hexdigest(),bad_rejected=len(bad),
                size_json=len(j),size_binary=len(raw),size_zlib=len(packed))
