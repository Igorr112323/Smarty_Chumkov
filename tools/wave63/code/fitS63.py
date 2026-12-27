"""S. Independently replayed three-level pointer estimates on all open folds."""
from common63 import *
from continuity63 import source
from factory63 import readmodel
import ground63 as base,lean63 as lean,resolve63 as res,scope63 as sc,reach63 as reach,stack63 as rt
from trainS63 import load,FOLDER,PLAN
STAGE='S'
GATES=tuple(x/1000 for x in range(425,751,25))
CUTS=(.25,.35,.45,.50,.55)
FORMS=(0,1,3)
MENU=list(itertools.product((1,2,3),range(3),range(4),GATES,CUTS,FORMS))
DIAG=[MENU.index((j,n,2,.700,.25,3)) for j in (1,2,3) for n in range(3)]
assert len(MENU)==7560
def coords(pred,x):return sum((rt.decide(v,x) for v in pred[x[0]-1]),())
def row_grid(memo,pred):
    encode,mat=memo
    if len(pred[0])==1:
        ids=np.empty((3,3,4,len(GATES),len(CUTS),len(FORMS)),dtype=np.int32)
        for i,parts in enumerate(pred):
            b,z,v,m=parts[0]
            start=encode(res.harmonize((),m,0))
            for k in range(3):
                mask=np.asarray(z[k])[:,None]>=np.asarray(GATES)[None,:]
                if not mask.any():ids[i,k]=start;continue
                items=[]
                for cut in CUTS:
                    options=reach.options(b,v[k],cut,m)
                    items.append([encode(res.harmonize(base.offsets(b,options[j]),m,0)) for j in FORMS])
                ids[i,k]=np.where(mask[:,:,None,None],np.asarray(items)[None,None,:,:],start)
        ids=ids.reshape(-1)
    else:ids=np.asarray([encode(coords(pred,r)) for r in MENU])
    return mat()[ids]
def prepare(g):
    ev=[sc.statements(r['model_output'],r['document_text']) for r in g]
    assert digest(ev)==read(RUN/'O/training.json')['events']
    result=[]
    for r,events in zip(g,ev,strict=True):
        a=r['model_output']
        q=list(lean.prepare(a,r['document_text']))
        parts=res.slices(events,[b['bounds'] for b,_ in q])
        result.append([(a,b,words,e) for (b,words),e in zip(q,parts,strict=True)])
    return result

def run():
    assert plan(STAGE)==PLAN
    assert read(FOLDER/'ready.json')['start']==sha(FOLDER/'start.json')
    assert all(sha(CODE/n)==v for n,v in read(FOLDER/'start.json')['files'].items())
    stage_start(STAGE,['fitS63.py','trainS63.py','stack63.py','memory63.py','ground63.py','lean63.py',
        'reach63.py','residual63.py','resolve63.py','scope63.py','density63.py','monotone63.py','facts63.py',
        'continuity63.py','factory63.py','fitA63.py'],MENU,DIAG)
    g,v,t,splits,groups,rec=source()
    docs=prepare(g)
    old=unpack(RUN/'Q/coords.z')
    folder=RUN/STAGE
    training={}
    data={s:{u:[None]*len(g) for u in ('C','T')} for s in splits}
    for s,f in splits.items():
        for k in range(5):
            ix,c,t=role(f,k)
            key=s+str(k)
            model=load(key)
            theta=model['theta']
            assert theta[:10]==readmodel('A',key)['theta'] and digest(ix)==model['index']
            info=dict(parent=sha(FOLDER/(key+'.json')),theta=digest(theta),n_pairs=len(ix),index=digest(ix))
            for side,ids in [('C',c),('T',t)]:
                for i in ids:
                    packet=[[rt.inputs(*spec,theta[:n])[0] for spec in docs[i]] for n in (10,11,12)]
                    data[s][side][i]=packet
                    assert jbytes(coords(packet,MENU[DIAG[0]]))==jbytes(old[s+'.'+side]['18651'][i])
                info[side]=digest([data[s][side][i] for i in ids])
            training[key]=info
    pack(folder/'signals.z',data)
    lock(folder/'training.json',dict(utc=now(),schemes=rec['schemes'],training=training,
        predecessor=sha(FOLDER/'ready.json'),signals=digest(data),equivalent='Q-18651'))
    arrays={}
    for s,f in splits.items():
        counts_matrix=np.zeros((5,len(MENU),25),dtype=np.int32)
        for i,r in enumerate(g):
            pred=data[s]['C'][i]
            grid=row_grid(table(r),pred)
            if i in (0,115,315):
                known={}
                for idx,x in enumerate(MENU):
                    z=coords(pred,x)
                    if z not in known:known[z]=contribution(r,z)
                    assert known[z]==tuple(grid[idx])
            counts_matrix[(f[i]-1)%5]+=grid
        arrays[s]=counts_matrix
    chosen=freeze_grid(STAGE,arrays,MENU,DIAG,True)
    def predict(s,side,n,x):return coords(data[s][side][n],x)
    evaluate_fold(STAGE,g,splits,MENU,arrays,predict,chosen)
    model=dict(theta=load('full')['theta'])
    assert model['theta']==load('repeat')['theta']
    lock(folder/'full.json',dict(utc=now(),model=digest(model),repeat=True,parent=sha(FOLDER/'ready.json')))
    print(STAGE,'complete',digest(model),now(),flush=True)
if __name__=='__main__':run()
