"""Synthetic-only validation of hybrid source geometry and C selection."""
import numpy as np
import p14_p15_full5 as h
from spanver.v7_token_labels import probability_spans
row={'pair_id':'s','model_output':'Первый факт. Второй факт. Третий факт.', 'document_text':'Первый факт. Второй факт. Третий факт.', 'spans':[{'start':0,'end':11}]}
text=row['model_output'];offsets=[[i,i+1] for i in range(len(text)) if not text[i].isspace()]
token={'offsets':offsets,'probabilities':[.8 if i<12 else .1 for i,j in offsets]}
native={'coordinates':[[0,11]],'probabilities':[.8]}
co,score,_=h.p14(row,native,token,.9,.2)
assert [0,11] in co and max(score)>0
assert all(0<=x<=1 for x in score)
assert len(h.windows(row))>=6
class T:
 def score(self,row,coords):return np.array([.7]*len(coords))
co2,scores,_=h.p15(row,native,token,.9,.2,T())
assert len(co2)==len(scores) and all(0<=x<=1 for x in scores)
policy,counts,index=h.choose([row],{'s':(co,score,0)})
assert counts[0]+counts[2]==1 and policy['threshold'] in (0.,.25,.5,.75,1.,None)
print('PASS hybrid candidate generation, voting, windows, C selection')
