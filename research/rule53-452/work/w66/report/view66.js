'use strict'
const el=id=>document.getElementById(id)
const fields=['coverage','one','iou','tokens','answers','tokens_fpr','answers_fpr','audit_fpr']
const titles=['Покрытие','Один к одному','Строгий IoU','Токены','Ответы','FPR токенов','FPR ответов','FPR кандидатов']
const banner=['F1','F1','F1','F1','F1','FPR','FPR','FPR']
const source=['coverage','one','iou','tokens','answers','tokens','answers','audit']
const labels=['D1','1 к 1','IoU','D2','D3','D4','D5','D6']
const protocol=['','','M1','M2','M3','M4','M5','M6']
const open=JSON.parse(el('study').textContent)
const data=open.folds
const confidence=open.ci
const name=el('name'), part=el('part'), choice=el('choice'), shape=el('shape')
const pair=x=>x.scheme+'-'+x.fold
const td=(t,c='')=>'<td class="'+c+'">'+t+'</td>'
const th=(t,c='')=>'<th scope="row" class="'+c+'">'+t+'</th>'
const fraction=v=>v.split('/').map(Number)
const number=v=>{const [n,d]=fraction(v);return n/d}
const display=x=>shape.value==='precise'?x:number(x).toFixed(6).replace('.',',')
const [good,bad]=['yes','no']
function test(rule,tag='') {
  if (!rule)return '—'
  let pass=rule.passed==='1'
  return '<span class="mark '+(pass?good:bad)+'">'+tag+(pass?'да':'нет')+'</span>'
}
const target=(r,k)=>r.thresholds[k]
const stamp=(r,i)=>target(r,i===1?'1:1':labels[i])
const coordinate=r=>r.scheme+' · '+(r.fold==='sum'?'сумма':r.fold)
function mainRows(rows) {
  let html=''
  for(const f of rows){
    let d=th('<button type="button" title="Показать счётчики" aria-pressed="'+(choice.value===pair(f))+'" data-key="'+pair(f)+'">'+coordinate(f)+'</button>')+td(f.pairs)
    fields.forEach((k,i)=>{
      const t=stamp(f,i)
      const active=!([1,2].includes(i))
      d+=td(display(f[k]),(active?t.passed==='1'?good:bad:'alt'))
    })
    d+=td(f.D+'/6',+f.D===6?good:bad)+td(f.M+'/6',+f.M===6?good:bad)
    html+='<tr class="'+(f.fold==='sum'?'sum ':'')+(choice.value===pair(f)?'selected':'')+'">'+d+'</tr>'
  }
  el('folds').innerHTML=html
}
function report(r) {
  const base=data.find(x=>x.method==='rule53'&&x.part===r.part&&pair(x)===pair(r))
  el('variant').textContent=open.names[r.method]
  el('block').textContent=r.part+' · '+coordinate(r)
  el('kind').textContent=r.part==='C'?'Калибровка C. На ней выбирались параметры.':(r.method.startsWith('fixed-')?
   'Один выбор на всех C. Другие фолды C включали эти же пары. Оценка оптимистична.':r.method.startsWith('nested-')?
   'Параметры каждой модели выбраны только на её C. Модели обучены на A, итоги измерены на T.':'Контрольные алгоритмы на тех же A и проверяемых парах.')
  el('picked').textContent=r.choice.replaceAll(',',' · ')
  el('meta').textContent='Выдано фрагментов '+r.predicted+'. Вне списка кандидатов '+r.outside+'. Верно определён тип у '+r.type_correct+' из '+r.type_denominator+' строгих совпадений.'
  let body=''
  fields.forEach((k,i)=>{
    const key=source[i]
    const raw=t=>t.counts[key]
    const q=raw(r)
    let cells=th(titles[i]+'<small>'+banner[i]+'</small>')
    cells+=[q.TP,q.FP,q.FN,q.TN||'—'].map(v=>td(v)).join('')
    cells+=td(display(q.precision))+td(display(q.recall))+td(display(r[k]),'current')+td(display(base[k]),'alt')
    const gates=[stamp(r,i),target(r,protocol[i])]
    for(const [j,g] of gates.entries()){
      const sign=i<5?' ≥ ':' ≤ '
      const missing=g&&+g.needed_at_same_denominator
      const descr=g?'<small>'+(j?protocol[i]:labels[i])+sign+g.threshold+'</small>':''
      cells+=td(g?test(g)+descr+(missing?'<small>'+ (i<5?'+':'−')+missing+(i<5?' TP':' FP')+'</small>':''):'—')
    }
    body+='<tr>'+cells+'</tr>'
  })
  el('detail').innerHTML=body
  const ci=confidence.filter(x=>x.scheme===r.scheme&&x.method===r.method)
  const show=r.fold==='sum'&&r.part==='T'&&ci.length===8
  el('uncertainty').hidden=!show
  if(show){
    let interval=''
    for(const [i,k] of fields.entries()){
      const p=ci.find(x=>x.metric===k)
      interval+='<tr>'+th(titles[i])+td(p.value)+td(p.lower+' … '+p.upper)+td(p.delta)+td(p.delta_lower+' … '+p.delta_upper)+'</tr>'
    }
    el('ci').innerHTML=interval
  }
}
function draw() {
  const rows=data.filter(x=>x.method===name.value&&x.part===part.value)
  const sel=rows.find(x=>pair(x)===choice.value)
  if(!sel||rows.length!==12) throw Error('Некорректный состав отчёта')
  mainRows(rows);report(sel)
  const sum=rows.filter(x=>x.fold!=='sum')
  el('mains').textContent=sum.filter(x=>+x.D===6).length+' из 10'
  el('strict').textContent=sum.filter(x=>+x.M===6).length+' из 10'
}
function select(k){choice.value=k;draw()}
el('folds').addEventListener('click',e=>{const btn=e.target.closest('button[data-key]');if(btn)select(btn.dataset.key)})
for(const n of [name,part,shape,choice])n.addEventListener('change',draw)
draw()
