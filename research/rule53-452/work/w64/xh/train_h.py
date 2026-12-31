"""Fine tune an open model in document-isolated folds, no product or VAL inference."""
from extract_h import *
import copy,random,struct,contextlib
EPOCHS=(1,2,4)
GATES=tuple(i/100 for i in range(14,65,2))
MENU=list(itertools.product(EPOCHS,range(5),GATES,range(12)))
assert len(MENU)==4680
def model_class(t):
    nn=t.nn
    class Decoder(nn.Module):
        def __init__(self,last):
            super().__init__()
            self.layer=copy.deepcopy(last)
            self.fc=nn.Sequential(nn.LayerNorm(312*4+12),nn.Linear(312*4+12,64),nn.GELU(),nn.Dropout(.15))
            self.token=nn.Linear(64,1)
            self.pair=nn.Sequential(nn.Linear(128,64),nn.GELU(),nn.Dropout(.15),nn.Linear(64,1))
        def forward(self,x,att,aid,dmask,amask,feat):
            out=self.layer(x,attention_mask=att,output_attentions=False)[0]
            z=t.gather(out,1,aid.unsqueeze(-1).expand(-1,-1,out.shape[-1]))
            mask=amask.unsqueeze(-1)
            align=t.bmm(t.nn.functional.normalize(z),t.nn.functional.normalize(out).transpose(1,2))*12.
            w=t.softmax(align+dmask,dim=2)
            context=t.bmm(w,out)
            mean=(z*mask).sum(1)/mask.sum(1).clamp_min(1.)
            h=self.fc(t.cat((z,context,z-context,z*context,feat*3.),dim=2))
            global_h=t.cat(((h*mask).sum(1)/mask.sum(1).clamp_min(1.),(h-1000.*(1-mask)).max(1).values),dim=1)
            return self.token(h).squeeze(-1),self.pair(global_h).squeeze(-1)
    return Decoder
def build(rows,atoms,matrix):
    offset=0;chunks=[]
    for k,ids,ty,mid,n,ix,attributes in rows:
        a=matrix[offset:offset+len(ids)]
        offset+=len(ids)
        assert a.shape==(len(ids),312) and mid>=3
        chunks.append((k,a,mid,n,ix,np.asarray(attributes,dtype=np.float32)))
    assert offset==len(matrix)
    return chunks
def batch(t,seq,windows,atoms,labels=None,nparts=None):
    bs=len(seq)
    d=max(len(windows[i][1]) for i in seq)
    a=max(windows[i][3] for i in seq)
    x=np.zeros((bs,d,312),np.float32)
    em=np.full((bs,1,1,d),-10000.,np.float32)
    extract=np.zeros((bs,a),np.int64)
    mask=np.zeros((bs,a),np.float32)
    support=np.full((bs,1,d),-10000.,np.float32)
    attrs=np.zeros((bs,a,12),np.float32)
    y=np.zeros((bs,a),np.float32);p=np.zeros(bs,np.float32)
    weights=np.zeros_like(y);units=np.zeros_like(p)
    for row,ix in enumerate(seq):
        k,matrix,mid,n,ids,local=windows[ix]
        x[row,:len(matrix)]=matrix
        em[row,:,:,:len(matrix)]=0.
        extract[row,:n]=np.arange(mid,mid+n)
        mask[row,:n]=1.
        support[row,:,1:mid-1]=0.
        attrs[row,:n]=local
        if labels is not None:
            vec,count=labels[k]
            p[row]=int(any(vec))
            y[row,:n]=[vec[j] for j in ids]
            weights[row,:n]=[1./len(vec)/count[j] for j in ids]
            units[row]=1./nparts[k]
    return tuple(map(t.from_numpy,(x,em,extract,support,mask,attrs))),tuple(map(t.from_numpy,(y,p,weights,units)))
def training_labels(g,index,windows,by,atoms):
    labels={}
    for k in index:
        bounds=atoms[k][0];gold=[(s['start'],s['end']) for s in g[k]['spans']]
        values=[int(any(a<=l<=b or a<=h<=b for a,b in gold)) for l,h in bounds]
        assert bool(gold)==any(values)
        count=collections.Counter(j for ix in by[k] for j in windows[ix][4])
        assert set(count)==set(range(len(values)))
        labels[k]=values,count
    return labels
def snapshot(m):
    payload=bytearray();meta={}
    for name,par in sorted(m.state_dict().items()):
        x=par.detach().cpu().contiguous().numpy()
        assert np.isfinite(x).all()
        meta[name]=[list(x.shape),x.dtype.str,len(payload),x.nbytes]
        payload.extend(x.tobytes(order='C'))
    return jbytes(meta)+b'\n'+bytes(payload)
def predict(t,m,windows,atoms,by,indices):
    m.eval()
    ordered=[i for k in indices for i in by[k]]
    pred={}
    with t.no_grad():
        for r in range(0,len(ordered),12):
            sub=ordered[r:r+12];inputs,_=batch(t,sub,windows,atoms)
            tok,doc=[t.sigmoid(f).detach().cpu().numpy() for f in m(*inputs)]
            for j,i in enumerate(sub):pred[i]=(tok[j,:windows[i][3]].tolist(),float(doc[j]))
    signals={}
    for i in indices:
        positions=[[] for _ in atoms[i][0]]
        total=cnt=0
        for ix in by[i]:
            toks,p=pred[ix]
            total+=p*len(toks);cnt+=len(toks)
            for j,q in zip(windows[ix][4],toks,strict=True):
                positions[j].append(q)
        assert all(positions)
        signals[i]=(total/cnt,tuple(sum(vs)/len(vs) for vs in positions))
    return signals
def one_fit(enc,windows,by,atoms,g,tr,cal,test,tag,attempt):
    t=enc.t
    seed=6427
    rng=random.Random(seed)
    t.manual_seed(seed)
    model=model_class(t)(enc.net.encoder.layer[-1])
    assert next(model.parameters()).device.type=='cpu'
    opt=t.optim.AdamW([{'params':model.layer.parameters(),'lr':3e-5},
        {'params':(p for n,p in model.named_parameters() if not n.startswith('layer.')),'lr':.001}],weight_decay=.01,foreach=False)
    fit=training_labels(g,tr,windows,by,atoms)
    indices=[i for k in tr for i in by[k]];unit_count=list(map(len,by))
    out={};checks={};loss_history=[]
    BCE=t.nn.functional.binary_cross_entropy_with_logits
    for e in range(1,5):
        start=time.perf_counter()
        model.train();rng.shuffle(indices);total=0.
        for index in range(0,len(indices),12):
            mini=indices[index:index+12]
            x,(y,p,wt,wu)=batch(t,mini,windows,atoms,fit,unit_count)
            opt.zero_grad(set_to_none=True)
            s,r=model(*x)
            loss=((BCE(s,y,reduction='none')*wt).sum()+(BCE(r,p,reduction='none')*wu).sum())/len(mini)
            total+=float(loss.detach())*len(mini)
            assert math.isfinite(total)
            loss.backward()
            t.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step()
        loss_history.append(total/len(tr))
        if e in EPOCHS:
            weights=snapshot(model)
            filename=P/'heads'/(tag+'-'+str(e)+'.bin')
            h=save_bytes(filename,weights)
            pred=predict(t,model,windows,atoms,by,cal+test)
            checks[str(e)]=dict(head=h,signal=digest(pred));out[e]=pred
        print(tag,'pass',attempt,'epoch',e,'training loss',round(loss_history[-1],6),'seconds',round(time.perf_counter()-start,1),now(),flush=True)
    return out,dict(sha_fit=digest(tr),tr=len(tr),size=len(indices),loss=loss_history,states=checks)

def decoder(data,atom):
    p,q=data
    bounds,sentences,literal=atom
    assert len(q)==len(bounds)
    means=[];n=0
    for l,h in sentences:
        start=n
        while n<len(bounds) and bounds[n][1]<=h:n+=1
        assert n>start and bounds[start][0]>=l
        means.append(sum(q[start:n])/(n-start))
    assert n==len(q)
    t=sum(q)/len(q);u=max(means)
    risks=(p,t,(p+t)*.5,(p+u)*.5,.60*p+.20*u+.20*t)
    if literal:return risks,((),)*12
    opts=[((bounds[0][0],bounds[-1][1]),),(sentences[means.index(u)],)]
    for rel in (.55,.7,.85,.95):
        keep=[i for i,x in enumerate(means) if x>=u*rel]
        opts.append(((sentences[keep[0]][0],sentences[keep[-1]][1]),))
        distinct=[];prev=-2
        for j in keep:
            if j!=prev+1:distinct.append(sentences[j])
            else:distinct[-1]=(distinct[-1][0],sentences[j][1])
            prev=j
        opts.append(tuple(distinct))
    for rel in (.5,.8):
        keep=[i for i,x in enumerate(q) if x>=rel*max(q)]
        opts.append(((bounds[keep[0]][0],bounds[keep[-1]][1]),))
    assert len(opts)==12
    return risks,opts
def fit_or_check(again=False):
    start=time.perf_counter()
    rec,enc=verified()
    g,empty,_,splits,groups,r=source_train()
    assert not empty
    rows,by,atoms,stats=chunks(enc,g)
    proof=read(HOME/'inputs.json')
    assert proof['registered']==sha(HOME/'input_start.json') and proof['repeat_exact']
    assert read(HOME/'input_start.json')['code']==sha(HOME/'extract_h.py')
    assert sha(P/'lower2.npy')==proof['array'] and proof['layout']==digest([rows,by,atoms])
    matrix=np.load(P/'lower2.npy',allow_pickle=False,mmap_mode='r')
    assert list(matrix.shape)==proof['shape'] and np.isfinite(matrix).all()
    windows=build(rows,atoms,matrix)
    if not again:
        begin(HOME,MENU,[HOME/'train_h.py',HOME/'extract_h.py',HOME.parent/'xb/xb64.py',HOME.parent/'xc/align_xc.py',HOME/'inputs.json'],
            dict(release=False,stages=EPOCHS,seed=6427,device='cpu',inputs=proof['array']))
    else:
        assert sha(HOME/'train_h.py')==read(HOME/'start.json')['inputs']['xh/train_h.py']
    log={};signals={}
    for s,fold in splits.items():
        for k in range(5):
            tr,cal,test=role(fold,k)
            name=s+str(k)
            dest=P/'signals'/(name+'.json');receipt=P/'fits'/(name+'.json')
            if not receipt.exists() or again:
                since=time.perf_counter()
                out,one=one_fit(enc,windows,by,atoms,g,tr,cal,test,name,3 if again else 1)
                if not again:
                    two,rep=one_fit(enc,windows,by,atoms,g,tr,cal,test,name,2)
                    assert out==two and one==rep
                    write_json(dest,out)
                    lock(receipt,dict(utc=now(),method=sha(HOME/'start.json'),rep=one,twice=True,saved=sha(dest),elapsed=time.perf_counter()-since))
                else:
                    assert read(receipt)['rep']==one
                    write_json(dest,out)
            rr=read(receipt)
            assert rr['method']==sha(HOME/'start.json') and rr['saved']==sha(dest) and rr['rep']['sha_fit']==digest(tr) and rr['twice']
            arr={int(e):{int(i):d for i,d in a.items()} for e,a in read(dest).items()}
            for e in EPOCHS:
                info=rr['rep']['states'][str(e)]
                assert set(arr[e])==set(cal+test)
                assert info['head']==sha(P/'heads'/(name+'-'+str(e)+'.bin')) and info['signal']==digest(arr[e])
            log[name]=dict(record=sha(receipt),**rr)
            signals[name]=arr
    lock(HOME/'training.json',dict(utc=now(),splits=r['schemes'],folds=log))
    if again:
        print('Separate process matched every fit',len(log),time.perf_counter()-start,flush=True)
        lock(HOME/'rechecked.json',dict(utc=now(),independent_process=True,records=sha(HOME/'training.json'),models=3*len(log)))
        return
    arrays={}
    for s,fold in splits.items():
        a=np.zeros((5,len(MENU),25),np.int32)
        for k in range(5):
            name=s+str(k)
            tr,cal,test=role(fold,k)
            for i in cal:
                code,mat=table(g[i]);none=code(())
                all_ids=[]
                for e in EPOCHS:
                    risk,opts=decoder(signals[name][e][i],atoms[i])
                    ix=np.where((np.array(risk)[:,None]>=np.array(GATES)[None,:])[:,:,None],np.array([code(x) for x in opts]),none)
                    all_ids.append(ix)
                a[k]+=mat()[np.asarray(all_ids).reshape(-1)]
        arrays[s]=a
    chosen=freeze(HOME,MENU,arrays,diagnostics={str(e):[i for i,t in enumerate(MENU) if t[0]==e] for e in EPOCHS})
    def call(s,part,i,k,j):
        e,r,gate,op=MENU[j]
        risks,opts=decoder(signals[s+str(k)][e][i],atoms[i])
        return opts[op] if risks[r]>=gate else ()
    report=metrics(HOME,MENU,g,splits,arrays,call)
    counts=write_counts(HOME/'counts.csv',vector_report('XH',report['metrics']))
    lock(HOME/'complete.json',dict(utc=now(),counts=counts,results=sha(HOME/'results.json'),diagnostic_only=True,
        training=sha(HOME/'training.json'),elapsed_seconds=time.perf_counter()-start,release=False))
    print('XH finished',sha(HOME/'complete.json'),flush=True)
if __name__=='__main__':
    assert sys.argv[1:] in (['fit'],['check'])
    fit_or_check(sys.argv[1]=='check')
