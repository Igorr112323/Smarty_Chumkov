"""Bind replacement utility to the verified weights of the same A."""
from start65 import *
import credload65 as parent
GP=parent.GP
GDIR=parent.GDIR
TRAIN=parent.TRAIN
BASE=parent.BASE
CRE=parent.CRE
ROOT65=U/'ridge/a1'
REG='d9d25a9e048a92111bc0e54d1f3c8ab66cbf8addbfc2b212728d886e43ddb842'
CODE='9dc51ebe6d18a0af52eba3daceaf16d77f989551c09f4b146be7552f6edebbb7'
RANK='ee74d6547f97c91905a3821dc9e6631744ffdb15a6232a87e72bf0c0e17e9c15'
def context_init(key,tag):
    h=parent.context_init(key,tag)
    assert sha(ROOT65.parent/'registration.json')==REG and sha(ROOT65.parent/'entry.json')==CODE
    base=read(ROOT65.parent/'registration.json')
    assert sha(ROOT65.parent/'plan.md')==base['plan']
    for a,b in {**base['inputs'],**read(ROOT65.parent/'entry.json')['programs']}.items():
        assert sha(U/a)==b,a
    assert sha(ROOT65/'complete.json')==RANK
    r=read(ROOT65/'complete.json')
    assert r['inputs']['entry']==CODE and r['inputs']['reg']==REG and not r['metrics'] and r['trained']==11
    assert r['inputs']['gfit']==key and r['start']==sha(ROOT65/'start.json')
    assert set(r['proof'])==set(FOLDNAMES+['full'])
    return h
def attachment(label,info):
    assert info['label']==label and label in FOLDNAMES+['full'] and sha(ROOT65/'complete.json')==RANK
    path=ROOT65/label
    assert sha(path/'complete.json')==read(ROOT65/'complete.json')['proof'][label]
    r=read(path/'complete.json');prior=read(TRAIN/label/'complete.json')
    assert r['start']==sha(path/'start.json') and r['verified']==sha(ROOT65/'verified.json')
    assert read(path/'start.json')['launch']==sha(ROOT65/'start.json')
    assert read(path/'start.json')['parent']==sha(U/'refit/first'/label/'complete.json')
    for k in ('fit','training','fast','record','features','excluded','gp','nested'):
        assert r[k]==prior[k],k
    assert r['fit']==info['fit_rows'] and r['credit']==prior['weights']==sha(TRAIN/label/'weights.json')
    assert prior['gp']==sha(GDIR/'a1'/label/'active.json')
    q=r['loss']
    assert r['fit_twice'] and r['prior_equal'] and q['n']==prior['loss']['n']
    assert q['n']<=q['spans']<=32*q['n'] and q['loss_check']<1.e-9
    assert [x['penalty']for x in q['fits']]==[4.,32.]
    for x in q['fits']:
        assert max(x['error'],x['raw_error'])<2.e-4 and x['gradient']<1.e-6
    assert sha(path/'weights.json')==r['weights']
    weights=read(path/'weights.json')
    assert weights['scale']==1000000 and len(weights['norm'])==91
    assert len(weights['coefs'])==2 and all(len(t)==3 and all(len(row)==91 for row in t)for t in weights['coefs'])
    return weights
def load(fold,info,reg,tag):
    prior=parent.load(fold,info,reg,tag)
    assert 'ridge65' not in prior
    return dict(prior,ridge65=attachment(fold,info))
