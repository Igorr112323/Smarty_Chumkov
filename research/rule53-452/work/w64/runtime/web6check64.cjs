'use strict';
const fs=require('node:fs'),crypto=require('node:crypto'),vm=require('node:vm'),assert=require('node:assert/strict');
const page=fs.readFileSync(process.argv[2],'utf8');
assert.equal(crypto.createHash('sha256').update(page).digest('hex'),'daa79ee30409408a1e6a4b9930ade6a3f91490d40544d32b9fe84ed6594881e7');
const body=page.slice(page.indexOf('function pointReader(answer){'),page.indexOf('async function check(){'));
assert.ok(body.includes('function display(data,answer){')&&body.includes('const points=spanReader(answer)'));
function element(tag,text='',className=''){
 return {tag,className,style:{},children:[String(text)],classList:{toggle(){}},
 append(...parts){this.children.push(...parts)},replaceChildren(...parts){this.children=[...parts]},
 focus(){},scrollIntoView(){},setAttribute(){},
 get textContent(){return this.children.map(t=>typeof t==='string'?t:t.textContent).join('')},
 set textContent(t){this.children=[String(t)]}};
}
const ids=new Map();
let fast=0,stream=0;
const context={document:{createDocumentFragment:()=>element('fragment')},el:element,report:element('div'),
 $:id=>{if(!ids.has(id))ids.set(id,element('div'));return ids.get(id)},
 matchMedia:()=>({matches:false}),pct:String,number:String,form:()=>'',Array:{from(t){fast++;return Array.from(t)}}};
vm.runInNewContext(body,context,{timeout:5000});
const original=context.pointReader;
context.pointReader=t=>{stream++;return original(t)};
function* data(){
 yield '';yield 'я';yield '💼';yield 'Сдам 🚚\nотчёт 𝟜, №1. A\u030a';
 for(const k of [4095,4096,4097]){
  yield 'а'.repeat(k);
  yield '🚋'.repeat(Math.floor(k/2))+(k%2?'я':'');
 }
 yield 'АБ 🧪\n'.repeat(400000);
 yield '🚋'.repeat(2000000);
 yield 'Ж'.repeat(2000000);
}
let count=0,short=0,long=0,rejections=0,spans=0,view=0,large=0,shown=0;
for(const s of data()){
 let n=0;
 for(const c of s)n++;
 if(n===2000000)large++;
 const cuts=[...new Set([0,1,Math.floor(n/3),Math.floor(2*n/3),n-1].filter(z=>z>=0&&z<n))].sort((a,b)=>a-b);
 const events=cuts.map(start=>({start,end:start,type:'number',risk:0.1,confidence:0.4}));
 const targeted=new Set([0,n,...cuts,...cuts.map(i=>i+1)]);
 const loc=new Map([[0,0]]);
 let j=0,k=0;
 for(const c of s){k+=c.length;if(targeted.has(++j))loc.set(j,k)}
 const f=fast,b=stream;
 let reader=context.spanReader(s);
 assert.equal(fast-f,+(s.length<=4096));assert.equal(stream-b,+(s.length>4096));
 if(s.length<=4096)short++;else long++;
 let start=0;
 for(const x of events){
  const [before,inside]=reader.take(x);
  assert.equal(before,s.slice(loc.get(start),loc.get(x.start)));
  assert.equal(inside,s.slice(loc.get(x.start),loc.get(x.end+1)));
  start=x.end+1;spans++;
 }
 assert.equal(reader.rest(),s.slice(loc.get(start)));
 for(const plan of [events.slice().reverse(),n?[{start:0,end:n-1,type:'entity',risk:0,confidence:0}]:[],[]]){
   context.display({spans:plan,answer_risk:0,ai_share:0,meta:{elapsed_ms:0}},s);
   const out=context.$('annotated'),notes=context.$('details');
   assert.equal(out.textContent,s);
   const marks=out.children.filter(c=>c.tag==='mark');
   assert.equal(marks.length,plan.length);
   assert.equal(notes.children.length,plan.length);
   marks.forEach((m,i)=>{
     assert.equal(notes.children[i].children.find(c=>c.className==='quote').textContent,m.textContent);
     const x=plan[plan.length-i-1];
     assert.equal(m.textContent,s.slice(loc.get(x.start),loc.get(x.end+1)));
   });
   view++;
 }
 const bad=[[-1,0],[0,-1],[0,n],[2,1],[.2,1],[0,1.5],[null,0],['0',0]];
 for(const [start,end] of bad){
   assert.throws(()=>context.spanReader(s).take({start,end}),e=>e.name==='RangeError');rejections++;
 }
 if(n){
   reader=context.spanReader(s);reader.take({start:0,end:0});
   assert.throws(()=>reader.take({start:0,end:0}),e=>e.name==='RangeError');rejections++;
 }
 count++;
}
const many=Array.from({length:768},(_,i)=>({start:i,end:i,risk:0,confidence:0,type:'entity'}));
const answer='🔩'.repeat(many.length);
context.display({spans:many,answer_risk:0,ai_share:0,meta:{elapsed_ms:0}},answer);
assert.equal(many.length,768);
assert.equal(context.$('annotated').textContent,answer);
shown=context.$('details').children.length;
assert.equal(shown,200);
assert.equal(context.$('limitNote').hidden,false);
console.log(JSON.stringify({version:process.version,cases:count,short,long,large,spans,view,rejections,shown,retained:many.length,browser:false}));
