"""Small controlled stress set, with and without a single typed substitution."""
import json
import re
from pathlib import Path
from difflib import SequenceMatcher
from spanver.measurement import measure
from spanver.module import verify
from tools.check_ranks import read

TOK = re.compile(r"\d+(?:[.,]\d+)?|[^\W\d_]+|[^\s]", re.UNICODE)
SENT = re.compile(r"[^.!?\n]+(?:[.!?]+|$)")
FLIPS = (('вправе','обязан'),('не менее','не более'),('может','должен'),('более','менее'),
         ('разрешено','запрещено'),('включает','исключает'),('до','после'))

def change(doc,ans):
    d=list(TOK.finditer(doc))
    a=list(TOK.finditer(ans))
    if min(len(d),len(a))<5 or max(len(d),len(a))>100:
        return
    s=[t.group().casefold() for t in d]
    t=[v.group().casefold() for v in a]
    ops=[op for op in SequenceMatcher(None,s,t,autojunk=False).get_opcodes() if op[0]!='equal']
    if len(ops)!=1:
        return
    op,i,j,l,r=ops[0]
    if len(s)-j+i<4 or l>=r:
        return
    old,new=' '.join(s[i:j]),' '.join(t[l:r])
    if (op=='insert' and new=='не') or (op=='replace' and (old,new) in FLIPS+tuple((b,a) for a,b in FLIPS)):
        kind='contradiction'
    elif op=='replace' and re.fullmatch(r'\d+(?:[.,]\d+)?',old) and re.fullmatch(r'\d+(?:[.,]\d+)?',new):
        kind='number'
    elif (op=='replace' and j-i==r-l==1 and i>0 and a[l].group().istitle() and d[i].group().istitle()):
        kind='entity'
    else:
        return
    return (a[l].start(),a[r-1].end()-1,kind)

def minimal(a,d):
    """Require an unambiguous edit relative to a single highly aligned statement."""
    result=[]
    if len(a)>5000 or len(d)>50000:
        return result
    units=[m.group().strip() for m in SENT.finditer(d)]
    known=set(t.casefold() for t in units)
    for m in SENT.finditer(a):
        text=m.group()
        if text.strip().casefold() in known:
            continue
        diff={v for u in units if abs(len(u)-len(text))<32 and (v:=change(u,text))}
        if len(diff)==1:
            x,y,label=diff.pop()
            result.append(dict(start=x+m.start(),end=y+m.start(),type=label))
    return result

def cases():
    for i in range(12):
        site=['Перми','Туле','Казани','Омске'][i%4]
        a,b=10+i,31+i
        for group,t,u,v in [
            ('number','Городской архив хранит {} экземпляров этого издания.',str(a),str(b)),
            ('date','Новое здание школы открыли в {} году.',str(1991+i),str(2010+i)),
            ('name','В этом году заседание состоялось в {}.',site,'Самаре'),
            ('modality','Исполнитель {} подать документы в суд до пятницы.','вправе','обязан'),
            ('bound','На выполнение работ отводится не {} десяти дней.','менее','более'),
            ('negative','Совет {}поддержал предложение о строительстве школы.','','не ')]:
            prefix=f'Материал номер {i+1}. '
            d=prefix+t.format(u)
            ans=prefix+t.format(v)
            l=len(prefix)+t.index('{}')
            r=l+len(v.strip())-1
            yield group,dict(document_text=d,model_output=ans,spans=[dict(start=l,end=r,text=ans[l:r+1])])
        d=f'Завод в {site} изготовил {a} станков. Доставка начнётся в мае.'
        for group,ans in [('copy',d),('omission',d.split('.')[0]+'.'),
                          ('paraphrase',f'В {site} завод выпустил {a} станков.')]:
            # No unsupported assertion is inserted by omitting a source sentence.
            yield group,dict(document_text=d,model_output=ans,spans=[])

def main():
    out={}
    items=list(cases())
    for split,rows in [('stress',[r for _,r in items]),('val',read('val'))]:
        original=[verify(r['model_output'],r['document_text'])['spans'] for r in rows]
        edits=[minimal(r['model_output'],r['document_text']) for r in rows]
        merged=[e or p for e,p in zip(edits,original)]
        out[split]={'edited_answers':sum(map(bool,edits))}
        for name,pre in [('production',original),('edit_only',edits),('replace_on_edit',merged)]:
            z=measure(rows,pre)
            out[split][name]=z
            print(split,name,z['span'],flush=True)
            if split=='stress':
                groups={}
                for key in sorted({k for k,r in items}):
                    keep=[j for j,(k,r) in enumerate(items) if k==key]
                    groups[key]=measure([rows[j] for j in keep],[pre[j] for j in keep])
                out[split][name+'_by_type']=groups
    Path('out/minimal.json').write_text(json.dumps(out,indent=1)+'\n','utf8',newline='\n')

if __name__=='__main__':
    main()
