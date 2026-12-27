"""Lean form of the original F and C path. Request-owned memory only."""
import ground63 as base
import monotone63 as mon
import density63 as density
from spanver.share_calibration import estimate

def docindex(source,cache,literal,identical):
    letters=[]
    one={}
    two={}
    three={}
    positions={}
    pairs={}
    triples={}
    prev=older=-1
    for loc,units in base._segments(source):
        if not identical:
            for l,r in units:
                literal.add(source[loc[l][0]:loc[r-1][1]])
        for _,_,raw in loc:
            item=cache.get(raw)
            h=item[2] if item is not None else base._norm(raw,cache)[2]
            j=len(letters)
            position=(j,0)
            letters.append(h)
            positions[h]=position
            one[h]=one.get(h,0)+1
            if prev>=0:
                pair=prev<<16|h
                two[pair]=two.get(pair,0)+1
                pairs[pair]=position
                if older>=0:
                    triple=older<<32|pair
                    three[triple]=three.get(triple,0)+1
                    triples[triple]=position
            older,prev=prev,h
    return (None,None,None,None,letters,one,two,three,positions,pairs,triples,None,None)
def prepare(a,d):
    src=base._HDR.sub('\n',d)
    identical=a.strip() in src
    cache={}
    copied=set()
    idx=docindex(src,cache,copied,identical)
    history=[{},{},0,-1,-1]
    for loc,us in base._segments(a):
        rows=[base._norm(x,cache) for _,_,x in loc]
        lm,_=base._next_counts(idx,rows,history)
        units=[]
        for l,r in us:
            start=loc[l][0]
            end=loc[r-1][1]
            units.append((l,r,start,end-1,identical or a[start:end] in copied))
        yield dict(bounds=units,coords=[(l,r-1) for l,r,_ in loc],lm=lm),rows

def design(a,b,channels,rows,extra=False):
    n_doc=b['lm'][0][0]
    broad=mon.summary(a[b['coords'][0][0]:b['coords'][-1][1]+1],rows,b['lm'],channels,n_doc,extra)
    bounds=[]
    units=[]
    for l,r,start,end,copied in b['bounds']:
        text=a[start:end+1]
        veto=copied or mon.abstains(text)
        bounds.append((l,r,start,end,veto))
        local=broad if r-l==len(rows) else mon.summary(text,rows[l:r],b['lm'][l:r],channels[l:r],n_doc,extra)
        units.append(local)
    return bounds,broad,units

def data(a,b,rows,theta):
    ch=base.channels(b['lm'],theta)
    bounds,broad,units=design(a,b,ch,rows)
    u=density.measures(broad,ch)
    local=[density.measures(x,ch[l:r]) for x,(l,r,*_) in zip(units,bounds)]
    values=tuple(tuple(row[j] for row in local) for j in range(6))
    terms=density.adjustments(len(ch),b['lm'][0][0])
    return (bounds,terms,u,values),ch

def run(a,d,theta):
    out=[]
    nt=0
    for b,rows in prepare(a,d):
        h,ch=data(a,b,rows,theta)
        out.extend(density.decide(h,['A',1,.675,.25,0]))
        nt+=len(ch)
    score,meta=estimate(a,d)
    return nt,len(out),score

