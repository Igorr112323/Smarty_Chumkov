"""Refine a flagged region by comparing it with nested natural claims.

A child can replace its parent only, never create a duplicate or extend
into another proposed interval. The language model sees no corpus metadata.
"""
from __future__ import annotations
import numpy as np
from .lattice38 import engineered,semantic
from .readout38 import predict

BASE=('global_g_content','global_weak_ratio','global_l_weighted','global_g_miss','global_r_abstain',
      'global_r_list','global_unsupported_numeric','global_subjective','global_weak_count')
PAIR=('g_content','g_ordered','g_miss','g_gap_share','g_weighted','g_num_miss','l_content','l_ordered','g_weak_gap',
      'g_name_miss','g_introduced_names','g_longest_match','l_gap_share','l_miss','l_weighted','l_soft','diff_neg',
      'text_in_doc','r_opinion','r_abstain','r_append','r_certainty','r_relation','r_uncertain','r_necessary',
      'number_conflict','weak_count','weak_ratio','weak_start','weak_end','weak_chars','subjective_unseen',
      'quantifiers','attribution','name_outside','unsupported_numeric','rare','content_mass','added_fraction')
FIELDS=('guard','semantic','contradiction','novelty','asserted_fact','asserted_shift','disc_ungrounded',
        'slot_gap','slot_missing','hybrid','modifier','detail_mass','content_claim','subjective','grounding','agree')
BET=('whole','sentence','portion','coverage','touch','head_fraction','relative_g_content','relative_l_weighted',
      'relative_g_gap_share','error_mass','added_fraction','proportional_terms','begins','finishes','colon','terminal')
STRATEGY={
    'direct':(1.,-1.,0.,0.,0.),
    'strict':(.45,-.65,.25,.15,.15),
    'joint':(.47,-.47,.19,.29,.05),
    'recall':(.61,-.45,.32,.04,.03),
    'precise':(.22,-.24,.26,.32,.19),
}

def proposals(D,K,m):
    owners=np.r_[0,np.cumsum(np.bincount(K))]
    uu=np.r_[0,np.cumsum(np.bincount(m['I']))]
    p=[];c=[]
    for j,(l,r)in enumerate(zip(owners,owners[1:])):
        index={tuple(box):int(l+a)for a,box in enumerate(D[l:r])}
        parents=[tuple(m['F'][j])]+[tuple(t)for t in m['B'][uu[j]:uu[j+1]]]
        for lo,hi in dict.fromkeys(parents):
            b=index[lo,hi]
            for (left,right),h in index.items():
                if left>=lo and right<=hi and h!=b:
                    p.append(b);c.append(h)
    return np.array(p,dtype='i8'),np.array(c,dtype='i8')

def design(m,z,L,D,K,names,language=True):
    p,c=proposals(D,K,m)
    columns={key:L[:,j] for j,key in enumerate(names)}
    def fields(k):
        return np.column_stack([columns[t]for t in k])
    side=fields(PAIR)
    outer=fields(BET)
    count=(D[:,1]-D[:,0]+1)
    fraction=count[c]/count[p]
    cut=np.column_stack([fraction,1.-fraction,np.sqrt(fraction),
        D[c,0]==D[p,0],D[c,1]==D[p,1],(D[c,0]-D[p,0])/count[p],(D[p,1]-D[c,1])/count[p]])
    # One local deficit normalized by the parent amount of missing evidence.
    extra=[]
    for name in ('g_miss','weak_count','g_gap_char','l_miss','terms','g_name_miss','new_time'):
        v=columns[name]
        part=v[c]/np.maximum(1.,v[p])
        extra+=[part,part-fraction,(v[c]-v[p]*fraction)/np.sqrt(v[p]+1)]
    X=[cut,fields(BASE)[p],outer[p],outer[c],side[p],side[c],side[c]-side[p],np.column_stack(extra)]
    if language:
        sem,keys=semantic(m,D,K,z,FIELDS)
        S={k:sem[:,j]for j,k in enumerate(keys)}
        for prefix in ('here','high','low','otherlow'):
            v=np.column_stack([S['proof_'+prefix+'_'+k]for k in FIELDS])
            X.extend([v[c],v[c]-v[p]])
    x=np.column_stack(X).astype('f4')
    if not np.isfinite(x).all():raise ValueError('invalid comparison')
    return p,c,x

def gain(estimate,kind):
    normalized=np.array(estimate,dtype='f8',copy=True)
    normalized[:,2:]=2.*normalized[:,2:]-1.
    return normalized@np.asarray(STRATEGY[kind])

def best(D,K,p,c,estimates,kind,scope):
    scores=gain(estimates,kind)
    if len(p)==0:return {}
    out={}
    for a,b,v in zip(p,c,scores):
        l,h=D[a];i,j=D[b]
        key=(int(K[a]),int(l),int(h))
        if scope=='substantial'and j-i+1<.33*(h-l+1):continue
        if scope=='detail'and j-i+1>.75*(h-l+1):continue
        # Prefer the highest expected advantage and preserve context in ties.
        candidate=(float(v),int(j-i+1),-int(i),int(i),int(j))
        if key not in out or candidate>out[key]:out[key]=candidate
    return out

def refine(proposals,choices,threshold):
    out=[]
    for j,boxes in enumerate(proposals):
        selected=[]
        for l,h in boxes:
            change=choices.get((j,l,h))
            if change is not None and change[0]>=threshold:
                l,h=change[-2:]
            selected.append((int(l),int(h)))
        out.append(selected)
    return out

def classify(a,src,m,z,selection,profile,head):
    if not selection:return []
    D,L,names=engineered(a,src.full,src)
    K=np.zeros(len(D),dtype='i8')
    p,c,X=design(m,z,L,D,K,names,head['language'])
    if not len(p):return selection
    estimates=predict(head['model'],X)
    winners=best(D,K,p,c,estimates,profile['kind'],profile['scope'])
    boxes=refine([[(l,h)for l,h,_ in selection]],winners,profile['threshold'])[0]
    return [(l,h,float(original[2]))for (l,h),original in zip(boxes,selection)]
