"""Regenerate the methodological reading guide from the fixed per-family and feature summaries."""
import sys,re,csv,io,os,json
from pathlib import Path
def rows(base,name):
    return list(csv.DictReader(io.StringIO((base/'tables'/(name+'.csv')).read_text('utf-8-sig'))))
def guide(base,notes):
    t=rows(base,'families')
    assert len(t)==39 and sum(int(z['options']) for z in t)==555153 and sum(int(z['retained']) for z in t)==253
    assert sum(z['v7_nested_D']==z['gkf_nested_D']=='True' for z in t)==24
    lines=[]
    for z in t:
        n=z['family']
        title=re.sub('^(?:Серия )?[A-Z]+[.] ','',z['title'])
        if n.startswith('P'):title='Проверка фактов отдельно' if n=='PH' else 'Проверка фактов совместно с '+n[1:]
        link='facts' if n.startswith('P') else n
        assert (base/'source/plans'/link/'plan.md').exists()
        ds=' / '.join('да' if z[k+'_nested_D']=='True' else 'нет' for k in ('v7','gkf'))
        a,b=[z[k+'_nested_folds'] for k in ('v7','gkf')]
        lines.append(f"| [{n}](source/plans/{link}/plan.md) | {title} | {z['options']} | {z['retained']} | {a}/5 | {b}/5 | {ds} |")
    data=rows(base,'models')
    assert [r['method'] for r in data[:4]]==['Q-18651','S-587','S-3107','S-5627']
    assert [int(r['bytes']) for r in data[:4]]==[495813,499485,499792,500090]
    for k in data[0]:
        if k.startswith(('v7_','gkf_','val_')) or k in ('folds_D','min_D'):assert len({r[k] for r in data[:4]})==1
    assert max(int(r['folds_D']) for r in data)==9 and sum(r['folds_D']=='9' for r in data)==15
    assert [sum(r[k]=='True' for r in data) for k in ('pass_D','pass_if_one','pass_if_iou','pass_M1_M6')]==[159,123,0,0]
    result=(notes/'method-head.md').read_text('utf8').strip()+'\n'+'\n'.join(lines)+'\n\n'+(notes/'method-tail.md').read_text('utf8').strip()+'\n'
    for key in ('S-587','S-3107','S-5627'):
        a={r['scope']:r['auc'] for r in rows(base,'signals') if r['feature']=='combined' and r['reference']==key and not r['fold'].isdigit()}
        assert ('| '+key+' | '+' | '.join(a[v]for v in ['v7.T','gkf.T','val'])+' |') in result
    return result.encode()
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from collect63 import w,k,copy,put
    note=w/'publication/notes'
    data=guide(k,note)
    for name in ('method-head.md','method-tail.md'):copy(note/name,k/'source/notes'/name)
    assert guide(k,k/'source/notes')==data
    put(k/'METHODS.md',data)
    copy(w/'code/methodguide63.py',k/'tools/methodguide63.py')
    print('Checked and exported',len(data),'bytes')
