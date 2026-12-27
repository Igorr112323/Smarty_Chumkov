"""Recover the two known parity exports for a controlled numerical test."""
from parity63 import *
NPLAN='ed4265b4bbf488c282a37aa6f39c4bae21dd5a6b8b463cd79eccf8f07edcb02e'
def restore_one(mode):
    assert plan('numeric')==NPLAN
    fn=functions()
    base=read(ROOT/'spanver/ranker_weights.json')
    if mode=='control61':
        q=unpack(Path(os.environ['W61_CODE'])/'model.json.z')
        payload=dict(base,candidate=q['D1'],pair=q['gate'])
        src=read(RUN/'audit/comparison.json')
        assert digest(q['D1'])==src['differences']['fresh_D1'] and digest(q['gate'])==src['differences']['fresh_gate']
        stat=dict(forest=digest(q['D1']),gate=digest(q['gate']),all_other_fields='fixed to 0.2.3 for ablation')
    else:
        info=read(RUN/'parity'/(mode+'_archive.json'))
        standardized=read(RUN/'parity/matrix_standardized.json')
        assert [m.__version__ for m in (np,scipy,sklearn,joblib,threadpoolctl)]==info['registration']['versions']
        g,v,t,prov=registry()
        aug,desc=fn.generate(t)
        assert desc==info['augmented']
        x,y,w,groups=train_matrix(fn,t+aug,{})
        assert hashlib.sha256(x.tobytes()+y.tobytes()+w.tobytes()).hexdigest()==info['matrix_sha']
        assert hashlib.sha256(x.tobytes()).hexdigest()==standardized['x']
        assert hashlib.sha256(w.tobytes()).hexdigest()==standardized['w']
        for sk in ('int32','int64'):
            assert hashlib.sha256(x.tobytes()+y.astype(sk).tobytes()+w.tobytes()).hexdigest()==standardized['y_'+sk]
        print(now(),'input equivalent',mode,len(y),flush=True)
        fitted=fn.fit(x,y,w,base['training']['parameters'])
        forest=fn.export(fitted)
        gate,_=fn.fit_pair(fitted,x,groups)
        payload=dict(base,candidate=forest,pair=gate)
        assert hashlib.sha256(fn.serialized(payload)).hexdigest()==info['repeat'][0]['assembled']
        ref=base['candidate']['trees']
        stats=[]
        differences=Counter()
        def walk(tree,indices,other):
            stack=[(0,indices)]
            while stack:
                j,sel=stack.pop()
                a,b=tree[j],other[j]
                if a['leaf']:
                    if a['v']!=b['v']:
                        differences['leaf']+=1
                        stats.append(abs(a['v']-b['v']))
                    continue
                assert a['f']==b['f'] and a['l']==b['l'] and a['r']==b['r']
                col=x[sel,a['f']]
                mask=col<=a['t']
                if a['t']!=b['t']:
                    differences['threshold']+=1
                    differences['row_node_changes']+=int(np.sum(mask!=(col<=b['t'])))
                    differences['split_on_'+fresh_ranker.FEATURE_NAMES[a['f']]]+=1
                    stats.append(abs(a['t']-b['t']))
                stack.append((a['l'],sel[mask]))
                stack.append((a['r'],sel[~mask]))
        if info['comparison']['structure']:
            for old,new in zip(ref,forest['trees'],strict=True):walk(old,np.arange(len(y)),new)
        stat=dict(differences=differences,maximum=max(stats,default=None),same_structure=info['comparison']['structure'],
                  input_equivalent=True,dtype=str(y.dtype),receipt=sha(RUN/'parity'/(mode+'_archive.json')))
    folder=RUN/'numeric'
    folder.mkdir(exist_ok=True)
    tmp=folder/(mode+'.json.z')
    blob=zlib.compress(fn.serialized(payload),level=6)
    if tmp.exists():assert tmp.read_bytes()==blob
    else:tmp.write_bytes(blob)
    stat.update(weights=hashlib.sha256(fn.serialized(payload)).hexdigest(),utc=now(),source=sha(Path(__file__)),plan=NPLAN)
    lock(folder/(mode+'.json'),stat)
    print('saved',mode,stat,flush=True)
if __name__=='__main__':restore_one(sys.argv[1])
