"""Small synthetic checks, no source payload."""
import numpy as np
import p16_p17_full5 as m
x=np.array([[1.]*16,[0.]*16,[0.]*16,[1.]*16]);data={'vectors':x,'qualities':np.array([.8,.1,.1,.1]),'labels':np.array([1.,0.,0.,0.]),'weights':np.array([.5]*4),'pair_offsets':np.array([0,2,4])}
for mode in ('P16a','P16b'):
 head=m.fit(data,[1,0],mode);assert m.score(x,head)[0]>m.score(x,head)[1]
row={'model_output':'Белый кот. Рыжий пёс.','spans':[{'start':0,'end':4}]};trans=m.transition([row]);text=row['model_output'];item={'offsets':[[i,i+1] for i,c in enumerate(text) if not c.isspace()],'probabilities':[.9 if i<5 else .1 for i,c in enumerate(text) if not c.isspace()]}
assert m.decode17(row,item,trans,0)==[{'start':0,'end':4}] and not m.decode17(row,item,trans,None)
print('PASS own-A ListNet/soft-F1 score order and BIO decoding')
