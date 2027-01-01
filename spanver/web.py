"""Single-file, offline, dependency-free interface. No input is persisted."""
PAGE = r"""<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spanver · Проверка ответа</title>
<style>
:root{color-scheme:light;--ink:#17191e;--muted:#646a76;--line:#e4e6eb;--blue:#315bea;--pale:#eef3ff;--shadow:0 2px 4px #20283b04,0 9px 32px #20283b05}
*{box-sizing:border-box}
body{margin:0;background:#f8f9fb;color:var(--ink);font:15px/1.5 -apple-system,BlinkMacSystemFont,"Inter","Segoe UI",sans-serif;-webkit-font-smoothing:antialiased}
button,textarea{font:inherit;color:inherit}
button{border:0;cursor:pointer;background:none;display:inline-flex;justify-content:center;align-items:center;gap:8px;font-weight:550;transition:background .18s,box-shadow .18s,transform .18s,color .18s;padding:8px 10px;border-radius:10px}
button:hover{background:#eff1f6}
button:active{transform:scale(.98)}
mark.long:focus-visible{outline:none}
mark.long>span{border-radius:inherit;border-bottom:2px solid transparent}
button:focus-visible,mark:focus-visible,mark.long:focus-visible>span,summary:focus-visible{outline:3px solid #97b1ff;outline-offset:3px}
button:disabled{cursor:wait;opacity:.68}
svg{fill:none;stroke:currentColor;stroke-linecap:round;stroke-linejoin:round;stroke-width:1.75;width:19px;height:19px;flex-shrink:0}
[hidden]{display:none!important}
nav{background:white;border-bottom:1px solid var(--line)}
.wrap{width:min(1100px,91%);margin:auto}
nav .wrap,.brand,.tools,.hint,.heading,.title,.bar,.tray,.actions,.part,.number,.privacy,.facts{display:flex;align-items:center}
nav .wrap,.heading,.bar,.tray,.actions,.part{justify-content:space-between}
nav .wrap{height:76px}
.brand{font-weight:690;font-size:22px;letter-spacing:-.9px;gap:10px}
.logo{width:34px;height:34px;background:var(--blue);border-radius:10px;display:grid;place-items:center;box-shadow:inset 0 1px 2px #ffffff66,0 2px 5px #315bea22}
.logo svg{color:white;width:26px;height:26px;stroke-width:2}
.tools{gap:18px;color:#474e59;font-size:14px}
.privacy,.hint{color:var(--muted);gap:7px}
.privacy svg,.hint svg,.tray svg{width:16px;height:16px}
.tools i{height:18px;width:1px;background:var(--line)}
main{padding:clamp(44px,7.9vh,92px) 0 64px}
h1,h2,h3,p{margin:0}
h1{font-size:clamp(35px,4vw,48px);letter-spacing:-.052em;font-weight:650;line-height:1.12}
.heading{align-items:flex-end;gap:24px;margin-bottom:32px}
.heading p{font-size:17px;margin-top:12px;color:var(--muted);letter-spacing:-.02em}
.secondary{font-size:14px;color:var(--blue);white-space:nowrap;padding:9px 13px;background:#fff;border:1px solid #dce2f0;box-shadow:0 1px 3px #22335106}
.secondary:hover{background:var(--pale);border-color:#cbd7fa}
.editors{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}
.panel,.report,dialog{background:#fff;border:1px solid var(--line);border-radius:20px;box-shadow:var(--shadow);min-width:0}
.panel{display:flex;flex-direction:column;transition:box-shadow .2s,border-color .2s;overflow:hidden}
.panel:focus-within,.panel.drag{border-color:#a7bcff;box-shadow:0 0 0 3px #dfE8ff}
.bar{padding:20px 24px 14px;gap:6px}
.title{gap:10px;font-size:18px;letter-spacing:-.025em;font-weight:620}
.title svg{width:21px;height:21px;color:var(--blue)}
.clear,.icon{width:33px;height:33px;padding:5px;color:var(--muted)}
.clear:disabled{opacity:0;visibility:hidden}
textarea{display:block;resize:none;width:100%;height:clamp(220px,29vh,360px);padding:2px 24px 20px;border:0;outline:none;background:none;line-height:1.65;font-size:16px;letter-spacing:-.012em}
textarea::placeholder{color:#858b98}
.tray{margin:0 22px;padding:11px 0 13px;border-top:1px solid #edf0f4;font-size:13px;color:var(--muted);font-variant-numeric:tabular-nums}
.tray button{font-weight:500;margin-left:-8px;color:#4c5361;min-height:36px}
.tray button:hover,.tools button:hover{color:var(--blue);background:var(--pale)}
.actions{margin-top:24px;gap:16px}
.hint{font-size:13px}
.primary{background:var(--blue);color:#fff;box-shadow:0 3px 7px #315bea26, inset 0 1px 1px #ffffff33;min-height:52px;letter-spacing:-.012em;font-size:16px;gap:16px;padding:14px 24px;border-radius:14px}
.primary:hover{transform:translateY(-1px);background:#254cd4;box-shadow:0 4px 13px #315bea38}
.primary:active{transform:translateY(0)}
kbd{font:12px inherit;font-size:12px;padding:1px 6px;background:white;border:1px solid #dee1e7;border-radius:5px}
.error{margin-top:12px;color:#a72a36;font-size:15px}
.report{margin-top:32px;padding:28px 32px;animation:show .28s ease-out;scroll-margin:18px}
h2{font-size:25px;font-weight:630;letter-spacing:-.04em;line-height:1.25}
h3{font-size:16px;letter-spacing:-.02em}
.facts{margin:22px 0;gap:30px;flex-wrap:wrap;font-size:14px;color:var(--muted)}
.facts b{margin-left:4px;color:var(--ink);font-size:17px;font-weight:600}
#annotated{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.85;font-size:17px;border-block:1px solid var(--line);padding:20px 0;margin-bottom:18px;max-height:380px;overflow:auto}
mark{color:#163693;background:#e1e9ff;border-bottom:2px solid #6b8eff;border-radius:3px;cursor:pointer}
mark.active{background:var(--blue);color:white}
.details{display:grid;grid-template-columns:minmax(0,1fr);gap:8px}
.row{width:100%;text-align:left;justify-content:flex-start;gap:14px;padding:12px 14px;font-size:14px;color:var(--muted);font-weight:400;flex-wrap:wrap;border:1px solid var(--line)}
.row.active{border-color:#b6c8fc;background:#f6f9ff}
.row strong{color:var(--ink);font-weight:600}
.row .quote{min-width:0;overflow:hidden;white-space:nowrap;text-overflow:ellipsis;flex:1 1 24%;color:var(--ink)}
.number{width:25px;height:25px;justify-content:center;background:var(--pale);color:var(--blue);border-radius:7px;font-weight:600}
small{display:block;margin-top:16px;color:var(--muted);font-size:13px}
dialog{width:min(480px,94vw);color:var(--ink);padding:28px;box-shadow:0 14px 64px #17191e26}
dialog[open]{animation:show .2s ease-out}
dialog::backdrop{background:#1a233044;backdrop-filter:blur(4px)}
dialog h3{margin-top:20px}
dialog p{color:#525966;font-size:15px;margin-top:5px}
@keyframes show{from{transform:translateY(7px);opacity:0}to{transform:none;opacity:1}}
@media(max-width:760px){
 nav .wrap{height:62px}.wrap{width:92%}.privacy span,.tools i,.shortcut{display:none}.tools{gap:4px}.brand{font-size:20px}.logo{width:30px;height:30px}
 main{padding:36px 0}.heading{align-items:flex-start;flex-direction:column;gap:16px;margin-bottom:18px}.heading p{font-size:15px;margin-top:9px}
 .editors{grid-template-columns:1fr;gap:14px}.panel,.report{border-radius:16px}.bar{padding:12px 16px 8px}
 textarea{height:142px;padding:4px 16px 12px}.title{font-size:17px}.tray{margin:0 16px;padding:6px 0}.tray button{min-height:40px}
 .actions{flex-direction:column-reverse;gap:8px;margin-top:16px}.primary{width:100%}.report{margin-top:20px;padding:18px 16px}.facts{gap:8px 18px}.facts b{font-size:15px}
 h2{font-size:21px}.row{gap:7px 9px}.row .quote{flex-basis:100%;order:3}.part{gap:8px}.part .secondary{padding:8px;font-size:13px}
}
@media(max-width:380px){.privacy{display:none}.tools button{padding:6px}.tray{font-size:12px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto!important}}
</style>
</head>
<body>
<svg aria-hidden="true" style="position:absolute;width:0;height:0"><defs>
<symbol id="cross" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></symbol>
<symbol id="upload" viewBox="0 0 24 24"><path d="M12 15V3m-5 5 5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/></symbol>
</defs></svg>
<nav><div class="wrap">
<div class="brand"><span class="logo"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 4H5a1 1 0 0 0-1 1v4m11-5h4a1 1 0 0 1 1 1v4M4 15v4a1 1 0 0 0 1 1h4m6 0h4a1 1 0 0 0 1-1v-4M8 12l3 3 5-6"/></svg></span>Spanver</div>
<div class="tools"><span class="privacy"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 5v2"/></svg><span>Локальный режим</span></span><i></i><button id="help">Как это работает<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.7 2.2c-1 .6-1.2 1-1.2 1.8m0 3h.01"/></svg></button></div>
</div></nav>
<main class="wrap">
<div class="heading"><div><h1>Проверка ответа</h1><p>Сравните ответ с документом и найдите утверждения без подтверждения.</p></div>
<button class="secondary" id="example"><svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="13" rx="2"/><path d="M15 5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2m7-3h4m-4 3h3"/></svg>Загрузить пример</button></div>
<div class="editors">
<section class="panel"><div class="bar"><label class="title" for="doc"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V10zM13 3v7h7M8 14h8M8 17h5"/></svg>Документ</label><button class="clear" aria-label="Очистить документ" disabled><svg><use href="#cross"/></svg></button></div>
<textarea id="doc" placeholder="Вставьте исходный текст…" spellcheck="false" autocomplete="off"></textarea>
<div class="tray"><input type="file" accept=".txt,.md,text/plain" hidden><button><svg><use href="#upload"/></svg>Открыть файл</button><span>0 знаков</span></div></section>
<section class="panel"><div class="bar"><label class="title" for="answer"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M21 14a4 4 0 0 1-4 4H9l-6 3V7a4 4 0 0 1 4-4h10a4 4 0 0 1 4 4zM8 9h8M8 13h5"/></svg>Ответ</label><button class="clear" aria-label="Очистить ответ" disabled><svg><use href="#cross"/></svg></button></div>
<textarea id="answer" placeholder="Вставьте ответ для проверки…" spellcheck="false" autocomplete="off"></textarea>
<div class="tray"><input type="file" accept=".txt,.md,text/plain" hidden><button><svg><use href="#upload"/></svg>Открыть файл</button><span>0 знаков</span></div></section>
</div>
<div class="actions"><div class="hint">До 2 млн знаков в каждом поле</div>
<div class="tools"><span class="hint shortcut"><kbd>Ctrl</kbd> + <kbd>Enter</kbd></span><button class="primary" id="run"><span>Проверить ответ</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16m-7-7 7 7-7 7"/></svg></button></div></div>
<p id="error" class="error" role="alert"></p>
<section id="report" class="report" hidden>
<div class="part"><h2 id="result" tabindex="-1" aria-live="polite"></h2><button id="save" class="secondary">Скачать JSON</button></div>
<div class="facts" id="facts"></div><div id="annotated"></div><div class="details" id="details"></div>
<small id="limitNote" hidden>Показаны первые 200 фрагментов. Полный список есть в JSON.</small>
<small>Позиции на экране считаются с единицы. В JSON отсчёт начинается с нуля. Проверьте выделенное по источнику.</small>
<small>Оценка участия ИИ основана на доле предложений, отличающихся от источника. По ней нельзя установить авторство.</small>
</section>
</main>
<dialog id="guide"><div class="part"><h2>Как это работает</h2><button class="icon" aria-label="Закрыть"><svg><use href="#cross"/></svg></button></div>
<h3>1. Добавьте два текста</h3><p>Вставьте документ и ответ или перетащите в поля файлы TXT или Markdown в кодировке UTF-8.</p>
<h3>2. Проверьте выделенное</h3><p>Нажмите на фрагмент или строку под ответом. Риск ответа равен наибольшему риску среди выделений. Отсутствие подсветки не гарантирует точности.</p>
<h3>3. Сверьтесь с документом</h3><p>Уверенность показывает оценку алгоритма. Доля ИИ оценивается по числу предложений, которые не повторяют источник. Пересказ человека тоже может дать высокую оценку. Установить авторство так нельзя.</p>
<h3>Данные остаются на компьютере</h3><p>Страница работает через локальный сервер. Тексты не отправляются во внешние сервисы и не записываются в историю приложения.</p></dialog>
<script>
'use strict';
const $=id=>document.getElementById(id), doc=$('doc'), box=$('answer'), run=$('run'), report=$('report'), guide=$('guide');
let generation=0, last=null;
const pct=p=>new Intl.NumberFormat('ru-RU',{style:'percent',maximumFractionDigits:1}).format(p);
const number=n=>n.toLocaleString('ru-RU');
function form(n,words){return words[n%10===1&&n%100!==11?0:n%10>=2&&n%10<=4&&(n%100<12||n%100>14)?1:2]}
function chars(s){let n=0;for(const c of s)n++;return n}
function invalidate(){generation++;last=null;$('annotated').onscroll=null;report.hidden=true;$('error').textContent='';$('annotated').replaceChildren();$('details').replaceChildren()}
const update=[];
document.querySelectorAll('.panel').forEach(panel=>{
 const area=panel.querySelector('textarea'), clear=panel.querySelector('.clear'), count=panel.querySelector('.tray span'), file=panel.querySelector('input');
 function refresh(){
  invalidate();
  const value=area.value, n=chars(value);
  // A single very long token has no ordinary word boundary to search for.
  area.style.lineBreak=n>16384&&!/\s/.test(value.trim())?'anywhere':'';
  clear.disabled=!n;count.textContent=number(n)+' '+form(n,['знак','знака','знаков']);count.classList.toggle('error',n>2000000)
 }
 update.push(refresh);area.oninput=refresh;clear.onclick=()=>{area.value='';refresh();area.focus()};
 panel.querySelector('.tray button').onclick=()=>file.click();
 async function read(f){
  if(!f)return;
  try{
   if(f.size>8000003)throw Error();
   const s=new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer());
   if(s.includes('\0')||chars(s)>2000000)throw Error();
   if(!area.value||confirm('Заменить текст в этом поле содержимым файла?')){area.value=s;refresh()}
  }catch(e){$('error').textContent='Выберите текстовый файл UTF-8 длиной до 2 млн знаков.'}
  file.value='';
 }
 file.onchange=()=>read(file.files[0]);
 panel.ondragover=e=>{e.preventDefault();panel.classList.add('drag')};panel.ondragleave=()=>panel.classList.remove('drag');
 panel.ondrop=e=>{e.preventDefault();panel.classList.remove('drag');read(e.dataTransfer.files[0])};refresh()
});
$('example').onclick=()=>{
 if((doc.value||box.value)&&!confirm('Заменить текущие тексты примером?'))return;
 doc.value='Выставка «Архитектура города» откроется 14 сентября.\n\nВ экспозиции представлено 120 фотографий. Вход для посетителей свободный.';
 box.value='Выставка «Архитектура города» откроется 18 сентября. В экспозиции представлено 150 фотографий. Вход для посетителей свободный.';
 update.forEach(fn=>fn());run.focus()
};
$('help').onclick=()=>guide.showModal();guide.querySelector('button').onclick=()=>guide.close();
$('save').onclick=()=>{if(!last)return;const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(last,null,2)],{type:'application/json'}));a.download='spanver.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500)};
function el(name,text,cls){const n=document.createElement(name);n.textContent=text;if(cls)n.className=cls;return n}
// API boundaries count Unicode code points. Keep the direct path for short answers.
// For large answers retain only the UTF-16 offsets needed by visible highlights.
function answerSlices(answer,visible){
 if(!visible.length)return {rest:()=>answer};
 if(answer.length<=65536){
  const points=Array.from(answer);
  return {range:(start,end)=>points.slice(start,end).join(''),
          quote:span=>points.slice(span.start,span.end+1).join(''),
          rest:start=>points.slice(start).join('')}
 }
 const offsets=new Map([[0,0]]);
 let pos=0,offset=0;
 for(const end of visible.flatMap(s=>[s.start,s.end+1]).sort((a,b)=>a-b)){
  while(pos<end&&offset<answer.length){
   offset+=answer.codePointAt(offset)>0xffff?2:1;
   pos++
  }
  offsets.set(end,offset)
 }
 const range=(start,end)=>answer.slice(offsets.get(start),offsets.get(end));
 return {range,quote:s=>range(s.start,s.end+1),rest:start=>answer.slice(offsets.get(start))}
}
// Keep text nodes bounded. Adjacent Text nodes add neither characters nor line breaks.
function appendText(parent,text){
 let start=0;
 while(text.length-start>16384){
  let cut=start+8192;
  const space=text.slice(cut,cut+8192).indexOf(' ');
  if(space>=0)cut+=space+1;
  else if(/[\ud800-\udbff]/.test(text[cut-1]))cut++;
  parent.append(text.slice(start,cut));
  start=cut
 }
 parent.append(text.slice(start))
}
// Keep one focus target. Trace only the visible part of an exceptionally
// long inline outline. Both ends lie outside the scroller unless actually visible.
function markText(mark,text){
 appendText(mark,text);
 if(text.length<=65536)return;
 const panel=$('annotated'), nodes=Array.from(mark.childNodes), range=new Range();
 const outline=document.createElement('span');
 function clipFocus(){
  if(!mark.matches(':focus-visible')||!getSelection().isCollapsed)return;
  const view=panel.getBoundingClientRect();
  if(outline.parentNode){
   const rect=outline.getBoundingClientRect();
   if((!outline.previousSibling||rect.top<view.top-64)&&
      (!outline.nextSibling||rect.bottom>view.bottom+64))return
  }
  function edge(index){range.selectNodeContents(nodes[index]);return range.getBoundingClientRect()}
  let left=0,right=nodes.length-1;
  while(left<right){
   const mid=(left+right)>>1;
   if(edge(mid).bottom<view.top-64)left=mid+1;else right=mid
  }
  let end=left;
  while(end+1<nodes.length&&edge(end).bottom<view.bottom+64)end++;
  left=Math.max(0,left-1);end=Math.min(nodes.length-1,end+1);
  if(outline.parentNode)outline.replaceWith(...outline.childNodes);
  nodes[left].before(outline);
  outline.append(...nodes.slice(left,end+1));
  mark.classList.add('long')
 }
 mark.onfocus=()=>{clipFocus();panel.onscroll=clipFocus};
 mark.addEventListener('keydown',clipFocus);
 mark.onblur=()=>{panel.onscroll=null}
}
function display(data,answer){
 const spans=data.spans.slice().sort((a,b)=>a.start-b.start), n=spans.length, output=$('annotated'), details=$('details'), facts=$('facts');
 output.style.lineBreak=box.style.lineBreak;
 const types={number:'Число или дата',temporal:'Время',entity:'Название',contradiction:'Противоречие',omission:'Пропуск',scope:'Уточнение',unsupported_addition:'Нет опоры'};
 $('result').textContent=n?number(n)+' '+form(n,['фрагмент','фрагмента','фрагментов'])+' для сверки':'Расхождений не найдено';
 facts.replaceChildren();output.replaceChildren();details.replaceChildren();
 for(const [name,v] of [['Риск ответа',pct(data.answer_risk)],['Оценка доли ИИ',pct(data.ai_share)],['Время',number(data.meta.elapsed_ms)+' мс']]){
  const f=el('span',name+' ');f.append(el('b',v));facts.append(f)
 }
 const method={alignment:'Сопоставление слов',stream:'Быстрая проверка',ranker:'Ранжирование',forest:'Классификатор'}[data.meta.method];
 if(method)facts.append(el('span',method));
 const note=el('span','Доля ИИ отражает долю предложений без точной копии в документе. Авторство неизвестно.');
 note.style.flexBasis='100%';facts.append(note);
 $('limitNote').hidden=n<=200;
 const visible=spans.slice(0,200), slices=answerSlices(answer,visible), marks=[],rows=[];let pos=0;
 visible.forEach((span,i)=>{
  const text=slices.quote(span);
  appendText(output,slices.range(pos,span.start));pos=span.end+1;
  const mark=el('mark','');markText(mark,text);mark.tabIndex=0;mark.setAttribute('role','button');marks.push(mark);output.append(mark);
  const row=el('button','','row'), quote=el('span','','quote');rows.push(row);
  appendText(quote,text);
  const label=span.start===span.end?number(span.start+1):number(span.start+1)+'–'+number(span.end+1);
  row.append(el('span',i+1,'number'),el('strong',types[span.type]||'Сверить'),quote,el('span','Позиция '+label),el('span','Риск '+pct(span.risk)),el('span','Уверенность '+pct(span.confidence)));
  details.append(row);
  function activate(target){[marks,rows].forEach(group=>group.forEach((e,j)=>e.classList.toggle('active',i===j)));target.scrollIntoView({block:'nearest'})}
  row.onclick=()=>activate(mark);mark.onclick=()=>activate(row);mark.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();mark.click()}}
 });
 appendText(output,slices.rest(pos));report.hidden=false;
 $('result').focus({preventScroll:true});report.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'instant':'smooth',block:'nearest'})
}
async function check(){
 if(run.disabled)return;
 invalidate();
 for(const input of [doc,box]){
  if(!input.value.trim()||chars(input.value)>2000000){$('error').textContent=input.value.trim()?'Сократите текст до 2 млн знаков.':input===doc?'Добавьте исходный документ.':'Добавьте ответ для проверки.';input.focus();return}
 }
 const answer=box.value, current=generation;
 run.disabled=true;run.firstElementChild.textContent='Проверяем…';
 try{
  const r=await fetch('/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({document:doc.value,answer})});
  const data=await r.json();if(generation!==current)return;
  if(!r.ok){$('error').textContent=data.error;return}
  last=data;display(data,answer)
 }catch(e){if(generation===current)$('error').textContent='Проверьте, запущен ли локальный сервер, и повторите попытку.'}
 finally{run.disabled=false;run.firstElementChild.textContent='Проверить ответ'}
}
run.onclick=check;document.addEventListener('keydown',e=>{if(!guide.open&&e.key==='Enter'&&(e.ctrlKey||e.metaKey)){e.preventDefault();check()}});
</script>
</body>
</html>"""
