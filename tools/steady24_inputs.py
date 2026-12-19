"""Construct records separately. The validation command only opens the two val views."""
from pathlib import Path
from tools.pivot_prepare import OUT,cache,read,rows,store
from spanver.steady24_policy import prepare
from spanver.cross23_jury import thresholds
def rules():
    gate=read(Path('tools/cross23_consensus_lock.json'))['plans']['balanced']['cfg']['cut']
    jury=thresholds(read(Path('tools/cross23_guard_lock.json'))['plans'])
    return gate,jury
def build(tag):
    ds=rows()
    cases=cache('cross23-'+tag)
    role='v' if tag=='mirror' else tag
    stats=cache('cond23');align=cache('align23-natural')
    raw=cache('post23-'+role)['plain']
    gate,jury=rules()
    if tag=='mirror':assert [(k,i) for k,i,_ in cases]==[(k,i) for k,i,_ in cache('cross23-v')]
    seq=[]
    for (k,i,p),post in zip(cases,raw,strict=True):
        kk=k if tag in ('v','t') else (k+1)%5
        assert (i>=551)==(role=='v')
        z=ds[i]
        state=prepare(z['model_output'],z['document_text'],p,post,stats[str((kk,i))],align[str((kk,i))],gate,jury)
        seq.append([k,i,kk,state])
    return seq
if __name__=='__main__':
    for tag in ['v','mirror']:
        group=build(tag)
        assert len(group)==750
        store('24-state-'+tag,group)
        print('val profiles',tag,len(group),flush=True)
