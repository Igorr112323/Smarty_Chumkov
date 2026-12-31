"""Reconstruct active XGO-5 and XGP-196 using only authenticated numeric files. No project imports."""
from identity4 import XM,XP,need,known,sha,js,stamp
XGD='6d82573936d05690681ff96a7f49deda1db3db8c55340778a758dd177f3421bc'
XGJ='c939c0be958239af07027a1ee05df6621a06a25ec84ca74b78cc1ecdb99e47c5'
ACTIVE='6557db8ad0f577cdf5012206c545bb727a2f21ccb764f4992c8e951de3fd4ae3'
CORE='15274c78781fe1a875cbeff77d3b9132cc227e00eebd6a96e2a37fed4a73812c'
import json
NUM={
 'XGO-5': {
  'recipe':[-1,5,0,0,0,0],
  'extra':'conv','folder':'xgo','port':'port46',
  'full':'b5082d03c3aa0a96ced359348b5c521c2528309fdbd376a6bbccf7291592b683',
  'active':'deb4b90dac6c54c4b71ce17d18c21483e0156082a2a517138e82e255f08e425f',
  'plain':'ee900ebdcdca6310bbd3d09fd65b5746885f9da1619a9caf9bb29fa73280d772'},
 'XGP-196': {
  'recipe':[0,0,1,0,1,1,2,0],
  'extra':'bidirectional','folder':'xgp','port':'port47',
  'full':'c0e65e575ff7c189c1a40578f83b868b425ddad3c0295ee3a3991a4de3797c0e',
  'active':'d3f39b345b827c6764d03c4bc85fb918be05a05735506c1da885fe0ab9297b7f',
  'plain':'97bcf2e4b54cf3cb75cf0ea5d61ae34cb0acdcb12a0d52a6ca1fa7de64c1d0d5'}}
def reconstruct(method,deps):
    plan=NUM[method]
    def load(rel,digest):
        if rel in deps:need(deps[rel]==digest,'model_source_registration')
        raw=known(rel,digest)
        data=json.loads(raw)
        need(js(data)==raw,'model_encoding')
        deps[rel]=digest
        return data
    full=load(plan['folder']+'/models/'+method+'.json',plan['full'])
    archive=load('qualification/'+plan['port']+'/active/full.json',plan['active'])
    gj=load('xgj/models/XGJ-799.json',XGJ)
    gj_active=load('transport799/active/full.json',ACTIVE)
    xm=load('xm/models/XM-3127.json',XM)
    xp=load('xp/models/XP-2982.json',XP)
    stripped={k:v for k,v in xp.items() if k!='forest'}
    stripped['recipe']=xm['recipe']
    need(js(stripped)==js(xm) and set(xp['forest'])=={'E','T','W'},'xp_parent')
    core=dict(xp,forest={'W':xp['forest']['W']})
    need(stamp(core)==CORE and len(core['forest']['W'][1])==72,'xp_projection')
    xgd=load('xgd/models/XGD-523.json',XGD)
    need(set(xgd)==set(xp)|{'schema','law','locator','xz'} and xgd['schema']=='xz64.1','xgd_layout')
    need(js({k:xgd[k] for k in xp})==js(dict(xp,recipe=xgd['recipe'])),'xgd_common')
    rank,heads=xgd['locator'][1]
    head=heads[1]
    selected=xgd['xz'][1]
    need(len(rank)==42 and list(map(len,head))==[42,42,42],'locator_layout')
    need(list(map(len,selected))==[52,52,5,5] and all(len(v)==53 for part in selected[2:] for v in part),'switch_widths')
    additional={'letters','tables'}
    need(set(gj)==set(xgd)|additional and js({k:gj[k] for k in xgd})==js(dict(xgd,recipe=gj['recipe'])),'head_parent')
    tables=gj['tables']
    letters=gj['letters']
    need(len(tables)==2 and len(letters)==3,'letters_shape')
    for row,lo,hi in zip(tables,(0,-64),(31,64),strict=True):
        need(len(row)==4096 and all(type(v) is int and lo<=v<=hi for v in row),'letters_table')
    for (mu,scale,rows),n in zip(letters,(16,16,32),strict=True):
        need(len(rows)==3 and all(len(x)==n and all(type(v)is int for v in x) for x in [mu,scale,*rows]),'letters_widths')
    result=dict(core,recipe=gj['recipe'],locator=[None,[rank,[None,head]]],xz=[None,selected,None,None,None],
                tables=tables,letters=[mu,scale,rows[:2]])
    need(gj['recipe']==[1,2,1,1,2,0] and js(result)==js(gj_active),'gj_projection')
    need(full['recipe']==plan['recipe'] and set(full)==set(gj)|{plan['extra']},'recipe_keys')
    need(js({k:full[k] for k in gj})==js(dict(gj,recipe=plan['recipe'])),'gj_ancestry')
    active=dict(result,recipe=plan['recipe'])
    if method=='XGP-196':
        choices=full['bidirectional']
        need(len(choices)==3 and len(choices[0])==3,'bidirectional_layout')
        centers,scales,coefficients=choices[0][1]
        gate=[centers,scales,coefficients[0]]
        need(len(coefficients)==3 and all(len(r)==46 and all(type(v) in (int,float) for v in r) for r in gate),'gate_width')
        active['gate196']=gate
    need(js(active)==js(archive) and stamp(active)==plan['active'] and sha(js(active)[:-1])==plan['plain'],'active_weights')
    need(len(active['theta'])==10 and js(active['theta'])==js(core['theta']),'active_calibration')
    return active
