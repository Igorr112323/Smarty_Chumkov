"""Local rule53 strengthening. Direct decision and factorised, development-only C grid."""
from . import logic65 as core
MASKS=(0,1,7)
VETO=(.14,.18,.22,.26,.30,.34,.38)
LOCAL=(.20,.30,.40,.50)
EXPAND=((.82,.70),(.82,.90),(.82,None),(.70,None),(.90,.90),(2.,None))
TRIM=(0,1,2,3,4,5)
FILTER=('off','copy','weak','mid')
BASE=(0,.14,.30,.82,.70,0,'off')
def normalized(text):
    return ' '.join(text.casefold().split())
class Support:
    def __init__(self,answer,document):
        self.answer=answer
        self.document=document
        self.doc=normalized(document)
        self.score=core.rule48.DocScore(document)
        self.sentences=core.rule44.answer_sentences(answer)
        self.cache={}
        self.numerals={}
    def wu(self,text):
        if text not in self.cache:self.cache[text]=self.score.wu(text)
        return self.cache[text]
    def absent(self,text,mask):
        new=mask&1
        numbers=core.corrected if new else core.rule43b.numbers
        if new not in self.numerals:self.numerals[new]=numbers(self.document)
        return bool(numbers(text)-self.numerals[new])
    def shrink(self,l,r,mask,mode):
        if not mode:return l,r
        seq=[s for s in self.sentences if l<=s[0] and s[1]<=r]
        if len(seq)<2:return l,r
        if mode==1:
            rest=[item for item in seq if normalized(item[2]) not in self.doc]
        elif mode in (2,3,4):
            threshold=(.20,.35,.50)[mode-2]
            rest=[item for item in seq if self.wu(item[2])>=threshold or self.absent(item[2],mask)]
        else:
            assert mode==5
            rank=sorted(seq,key=lambda z:-self.wu(z[2]))
            if self.wu(rank[0][2])<.50 or self.wu(rank[1][2])>=.35:return l,r
            rest=rank[:1]
        if not rest or len(rest)==len(seq):return l,r
        return rest[0][0],rest[-1][1]
    def refine(self,current,mask,trim,flt,has_raw):
        if not current:return []
        if trim==5 and not (len(current)==1 and current[0]['start']==0 and current[0]['end']==len(self.answer)-1):
            trim=0
        out=[]
        for s in current:
            l,r=self.shrink(s['start'],s['end'],mask,trim)
            out.append(dict(s,start=l,end=r))
        out=core.rule53.merge_adjacent(out,1,None)
        if not has_raw or flt=='off':return out
        kept=[]
        for s in out:
            text=self.answer[s['start']:s['end']+1]
            if normalized(text) in self.doc:continue
            if flt!='copy' and self.wu(text)<(.14 if flt=='weak' else .23) and not self.absent(text,mask):continue
            kept.append(s)
        return kept
def transform(spans,answer,document,params,*,state=None):
    mask,veto,local,whole,share,trim,flt=params
    cur=core.transform(spans,answer,document,mask,score=state,veto=veto,span=local,whole=whole,share=share)
    if not cur or (not trim and flt=='off'):return cur
    state=state or Support(answer,document)
    return state.refine(cur,mask,trim,flt,bool(spans))
