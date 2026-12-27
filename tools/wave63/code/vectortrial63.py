"""Compare continuous outputs on an additional synthetic corpus. Never applies decisions to the corpus."""
import json,sys,os,hashlib,zipfile,struct,re,math,random,stat
from pathlib import Path
COUNTS=[1,3,7,11,16,31,63,95,96,97,127,191,255,256,257,511]
NAMES=['attention_entropy_normalized','document_attention_mass','context_cosine','surprisal_nats','posterior_document_mass','token_risk']
EXPECT='6feed4cf7f5adcb7fa6acf872a08b3318408467948f488ca8f292e59e7da71aa'
def digest(d):return hashlib.sha256(d).hexdigest()
def raw(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def save(p,v):
    with p.open('xb') as f:f.write(raw(v)+b'\n')
def block(tag,args):
    if tag.startswith('socket.') or tag in ('subprocess.Popen','os.system','os.spawn'):raise PermissionError(tag)
def synthetic():
    rng=random.Random(6327001)
    words='макет оконный проём направляющую вырезали 12,5 см. В среду заказ доставили без ручек. 17 × 25 мм. Доставили? нет деревянный крепёж проверяли дважды №27'.split()
    other='Синий поезд задержали утром на станции. Вагон следовал из Перми до Омска после замены тормозов. Дежурный уточнил время прибытия 09:10'.split()
    for i,n in enumerate(COUNTS):
        for j in range(4):
            vector=['СерияЛ'+str(i+1)+'ч'+str(j+1)]
            while len(vector)<n:
                seq=words.copy();rng.shuffle(seq);vector.extend(seq)
            vector=vector[:n]
            doc=vector.copy()
            if j==1:
                for t in range(0,n,5):doc[t]=rng.choice(other)
            if j==2:rng.shuffle(doc)
            if j==3:doc=[rng.choice(other) for _ in range(n+3)]
            yield ' '.join(vector),' '.join(doc)
def double(x):return struct.pack('>d',float(x))
def order(b):
    v=int.from_bytes(b,'big')
    return (1<<64)-1-v if (v>>63) else v+(1<<63)
def main(mode,archive,work,reference):
    assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.flags.dont_write_bytecode
    assert sys.version_info[:3]==((3,11,9) if mode=='base' else (3,11,18))
    sys.addaudithook(block)
    assert digest(archive.read_bytes())==EXPECT
    work.mkdir()
    with zipfile.ZipFile(archive) as z:
        assert not z.testzip()
        for a in z.infolist():
            assert work in (work/a.filename).resolve().parents and not stat.S_ISLNK(a.external_attr>>16)
            assert '..' not in a.filename and '\\' not in a.filename and ':' not in a.filename
            z.extract(a,work)
    sys.path.insert(0,str(work))
    from spanver import product as pr
    assert Path(pr.__file__).resolve()==work/'spanver/product.py'
    inputs=list(synthetic())
    assert len(inputs)==len({a for a,d in inputs})==64
    pairs=[]
    stream=hashlib.sha256()
    bits=[hashlib.sha256() for _ in NAMES]
    for i,(a,d) in enumerate(inputs):
        obj=pr.verify(a,d,backend='compact')
        assert list(obj['meta']['token_features'])==NAMES[:5]
        del obj['meta']['elapsed_ms']
        items=list(pr.iter_tokens(a,d))
        assert len(items)==COUNTS[i//4]
        for t,m in zip(items,re.finditer(r'\S+',a),strict=True):
            assert set(t)=={'start','end','features','risk'} and [t['start'],t['end']]==[m.start(),m.end()-1]
            v=[*t['features'],t['risk']]
            assert len(v)==len(NAMES) and all(math.isfinite(x) for x in v)
            assert all(-0.00000000001<=v[j]<=1.00000000001 for j in (0,1,2,4,5)) and v[3]>=0
            for h,x in zip(bits,v):h.update(double(x))
            stream.update(raw(t))
        pairs.append(dict(full=obj,spans=[(z['start'],z['end']) for z in obj['spans']],tokens=items))
    result=dict(python=sys.version.split()[0],system=sys.platform,pairs=len(pairs),inputs=digest(raw(inputs)),archive=EXPECT,
                tokens=sum(len(e['tokens']) for e in pairs),numbers=[q.hexdigest() for q in bits],features=stream.hexdigest(),
                spans=digest(raw([e['spans'] for e in pairs])),full=digest(raw([e['full'] for e in pairs])),names=NAMES,
                driver=digest(Path(__file__).read_bytes()))
    assert result['tokens']==sum(COUNTS)*4
    if mode=='base':
        save(reference,pairs)
    else:
        assert mode=='compare'
        previous=json.loads(reference.read_bytes())
        assert len(previous)==64
        counts={n:dict(n=0,values=0,bytes=0,maximum=0.,spacing=0) for n in NAMES}
        changes=dict(full=0,spans=0,bounds=0,tokens=0)
        for x,y in zip(previous,pairs,strict=True):
            for f in ['full','spans']:changes[f]+=int(raw(x[f])!=raw(y[f]))
            for a,b in zip(x['tokens'],y['tokens'],strict=True):
                changes['bounds']+=int((a['start'],a['end'])!=(b['start'],b['end']))
                changes['tokens']+=int(raw(a)!=raw(b))
                for name,l,r in zip(NAMES,[*a['features'],a['risk']],[*b['features'],b['risk']],strict=True):
                    h=counts[name]
                    h['n']+=1;h['values']+=int(l!=r);h['bytes']+=int(double(l)!=double(r))
                    h['maximum']=max(h['maximum'],abs(l-r))
                    h['spacing']=max(h['spacing'],abs(order(double(l))-order(double(r))))
        result.update(changes=changes,columns=counts)
    result['reference']=digest(reference.read_bytes())
    print(raw(result).decode(),flush=True)
if __name__=='__main__':main(sys.argv[1],*(Path(v).resolve() for v in sys.argv[2:]))
