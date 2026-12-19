"""Public synthetic regression checks; no dataset/model downloads."""
import numpy as np
import p11_teacher_full5 as p11
import p12_p13_full5 as p13
import v7_ac_collect as v

row={'model_output':'  Первая фраза. Вторая фраза!  ', 'document_text':'Первая фраза. Другая фраза.', 'spans':[],'pair_id':'synthetic'}
coords=p13.sentences(row)
assert [row['model_output'][a:b+1] for a,b in coords]==['Первая фраза.','Вторая фраза!']
assert np.allclose(p13.mixed_score([.2,.8],np.array([.1,.9]),0),[.2,.8])
values=p13.mixed_score([.5,.5],np.array([.1,.9]),1)
assert values[0]<.5<values[1]
x=np.array([[0.,0.],[1.,1.],[2.,2.],[3.,3.]])
head=p11.fit(x,np.array([0.,0.,1.,1.]),np.ones(4))
s=p11.score(x,head);assert s[0]<s[-1]
row['spans']=[{'start':coords[0][0],'end':coords[0][1]}]
assert v.p5_counts(row,[{'start':coords[0][0],'end':coords[0][1]}])[:3]==[1,0,0]
print('PASS synthetic segmentation, residual identity, teacher orientation, fit, evaluator')
