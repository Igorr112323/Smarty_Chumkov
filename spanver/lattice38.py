"""Propose full, sentence and clause spans; compute text-only features per region."""
from bisect import bisect_left,bisect_right
from functools import lru_cache
import math,re
import numpy as np
from .fact38 import Source,Bag,plain,trim
from .levels38 import intervals,details
from .protocol_candidates import candidate_spans


def regions(a):
    whole,parts=intervals(a)
    units=[(i,j-1)for i,j in parts]
    entire=whole[0],whole[1]-1
    candidates={(i,j)for i,j,_ in candidate_spans(a)}
    candidates.add(entire)
    candidates.update(units)
    return entire,units,sorted(candidates)


ALIGN=['g_soft','g_overlap','g_ordered','g_content','g_gap_share','g_weighted','g_miss','g_gap_char',
       'g_introduced_names','g_name_miss','g_num_miss','g_longest_match','g_weak_gap','g_start_overlap','g_end_overlap',
       'l_soft','l_overlap','l_ordered','l_miss','l_content','l_gap_share','l_weighted',
       'relevance','num_context','text_in_doc','diff_neg','diff_necessary','number_conflict',
       'r_abstain','r_append','r_certainty','r_opinion','r_uncertain','r_attribution',
       'r_quant','r_comparison','r_necessary','r_neg','r_possibility','r_relation','r_time',
       'r_change','r_list','terms','proper','qmark','digits','commas','breaks']
REL=['g_content','g_gap_share','g_ordered','g_weighted','l_weighted','l_gap_share','r_abstain',
     'r_opinion','g_name_miss','g_num_miss','g_miss','g_gap_char','terms','g_introduced_names']
SUBJECTIVE=re.compile(r'\b(?:необычн\w*|превосход\w*|сам\w{2,}|отличн\w*|успешн\w*|особенн\w*|известн\w*|выдающ\w*|редк\w*|единственн\w*|популярн\w*|худш\w*|лучш\w*|уникальн\w*|любим\w*|радикальн\w*|беспрецедентн\w*|идеальн\w*|наибол\w*|мног\w*|необыкновенн\w*|предпочита\w*|счита\w*|спорн\w*|слав\w*|важн\w*|эффективн\w*|трудн\w*|значительн\w*|удивительн\w*|полага\w*|безусловн\w*|широко|знаменит\w*)\b',re.I)
QUANTIFIER=re.compile(r'\b(?:всем\w*|нигде|почти|всегда|точно|безусловно|большинств\w*|половин\w*|почти|перв\w*|никогда|лишь|кажд\w*|тысяч\w*|нескольк\w*|мног\w*|редко|иногда|часто|обычно|обычн\w*|част\w*|некотор\w*|единственн\w*|втор\w*|два|две|четыре|пять|три)\b',re.I)
NUM=re.compile(r'(?<!\w)(?:1[4-9]\d\d|20\d\d|\d+(?:[.,]\d+)?)\b')
REPORTING=re.compile(r'\b(?:в (?:документ\w*|тексте|статье|материал\w*)|по данным|некоторые|иногда|часто|отмеча\w*|как известно|счита\w*|согласно|по мнению|отдельн\w*|говорят|принято|историк\w*)\b',re.I)


def engineered(a,d,source=None):
    source=source or Source(d)
    entire,units,boxes=regions(a)
    n=entire[1]-entire[0]+1
    separators=set(';:.,?!…\n')
    @lru_cache(None)
    def describe(l,h):
        raw=a[l:h+1]
        v,bag=details(a,source,l,h+1)
        f={k:v[k]for k in ALIGN}
        missing=bag.bag-source.raw.bag
        total=max(1,len(bag.terms))
        prefix=0
        suffix=0
        for x in bag.terms:
            if x in source.raw.bag:break
            prefix+=1
        for x in reversed(bag.terms):
            if x in source.raw.bag:break
            suffix+=1
        foreign=[t for t in bag.terms if t in missing and t[:5] not in source.raw.short]
        unknown=[s for s in foreign if not s[0].isdigit()]
        f.update(weak_count=len(foreign),weak_ratio=len(foreign)/total,
            weak_end=suffix/total,weak_start=prefix/total,weak_chars=sum(len(s)for s in unknown)/total,
            subjective=len(SUBJECTIVE.findall(raw)),quantifiers=len(QUANTIFIER.findall(raw)),
            attribution=bool(REPORTING.search(raw)),new_time=sum(x not in source.raw.nums for x in NUM.findall(raw)),
            distinct=len(bag.bag)/total,quoted='«'in raw or '"'in raw,
            named=bool(bag.names),name_outside=len(bag.names-source.raw.bag),
            unsupported_numeric=bool(bag.nums-source.raw.nums))
        f['subjective_unseen']=sum(bool(SUBJECTIVE.fullmatch(w))for w in bag.words if w[:5].casefold()not in source.raw.short)
        f['rare']=sum(source.df[w]==1 for w in bag.terms)/total
        return f
    overall=describe(*entire)
    summary=[describe(*box)for box in units]
    trends={k:[u[k]for u in summary]for k in REL}
    categories={'global_'+k:overall[k]for k in (*REL,'text_in_doc','weak_ratio','digits','r_list','r_append','qmark','r_necessary','r_uncertain','r_attribution','attribution','subjective','quantifiers','unsupported_numeric','weak_count')}
    for k in ('g_content','g_gap_share','g_miss','g_num_miss','g_introduced_names','l_weighted'):
        categories['best_'+k]=max(trends[k])
        categories['worst_'+k]=min(trends[k])
    out=[]
    spans=set(units)
    for lo,hi in boxes:
        hit=[j for j,(l,r)in enumerate(units)if l<=hi and r>=lo]
        fraction=(hi-lo+1)/n
        cover=sum(hi>=r and lo<=l for l,r in units)
        left=lo-entire[0]
        right=entire[1]-hi
        head=hit[0]if hit else 0
        tail=hit[-1]if hit else head
        candidate=describe(lo,hi)
        v=dict(whole=int((lo,hi)==entire),sentence=int((lo,hi)in spans),portion=fraction,
            length=hi-lo+1,chars=n,total_units=len(units),touch=len(hit),contained=cover,coverage=cover/len(units),
            start=left==0,end=right==0,relative_start=left/n,relative_end=right/n,
            begins=lo==units[head][0],finishes=hi==units[tail][1],
            head_fraction=(hi-lo+1)/max(1,units[tail][1]-units[head][0]+1),
            left_missing=left,right_missing=right,colon=a[hi] in ',;:',terminal=a[hi]in '.!?…',
            proportional_terms=candidate['terms']/max(1,overall['terms']),
            error_mass=candidate['g_miss']/max(1,overall['g_miss']),
            content_mass=candidate['g_gap_char']/max(1,overall['g_gap_char']),
            added_fraction=(candidate['g_miss']-overall['g_miss']*fraction)/max(1,overall['g_miss']))
        v.update(candidate)
        v.update(categories)
        for k,values in trends.items():
            value=candidate[k]
            others=values[:head]+values[tail+1:]
            rest=sum(others)/len(others)if others else overall[k]
            v['relative_'+k]=value-rest
            v['vs_global_'+k]=value-overall[k]
        out.append(v)
    columns=sorted(out[0])
    return np.asarray(boxes,dtype=np.int64),np.array([[v[k]for k in columns]for v in out],dtype='f4'),columns


def semantic(mat,bounds,owner,sensors,keys):
    """Attach contrasts to a single region, including the surrounding units."""
    indices=mat['I']
    starts=np.r_[0,np.cumsum(np.bincount(indices))]
    n=len(mat['F'])
    places=np.r_[0,np.cumsum(np.bincount(owner,minlength=n))]
    z0,z1=sensors
    pair=np.column_stack([z0[k]for k in keys])
    risk=np.column_stack([z1[k]for k in keys])
    results=[]
    for i in range(n):
        units=mat['B'][starts[i]:starts[i+1]]
        claims=risk[starts[i]:starts[i+1]]
        boxes=bounds[places[i]:places[i+1]]
        l,r=boxes.T
        a,b=units.T
        overlap=np.maximum(0,np.minimum(r[:,None],b)-np.maximum(l[:,None],a)+1)
        active=overlap>0
        missing=~active
        avg=overlap@claims/np.maximum(1,overlap.sum(1,keepdims=True))
        outside=missing@claims/np.maximum(1,missing.sum(1,keepdims=True))
        at=np.broadcast_to(pair[i],avg.shape)
        high=np.max(np.where(active[:,:,None],claims[None,:,:],0.),axis=1)
        low=np.min(np.where(active[:,:,None],claims[None,:,:],1.),axis=1)
        high_out=np.max(np.where(missing[:,:,None],claims[None,:,:],0.),axis=1)
        low_out=np.min(np.where(missing[:,:,None],claims[None,:,:],1.),axis=1)
        shift=avg-outside
        overall=np.broadcast_to(claims.mean(0),avg.shape)
        peak=np.broadcast_to(claims.max(0),avg.shape)
        results.append(np.column_stack([at,avg,low,high,outside,low_out,high_out,shift,avg-at,overall,peak]))
    names=[f'proof_{block}_{name}'for block in ('all','here','low','high','other','otherlow','otherhigh','shift','diff','mean','peak')for name in keys]
    return np.vstack(results).astype('f4'),names
