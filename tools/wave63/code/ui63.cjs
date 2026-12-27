'use strict';
// Execute only the identical, pinned application script. All controls and
// requests below are in memory. No network, file imports or browser profile.
const vm=require('node:vm'), assert=require('node:assert/strict');
let raw='';
process.stdin.setEncoding('utf8');
process.stdin.on('data',d=>raw+=d);
process.stdin.on('end',()=>main(JSON.parse(raw)).catch(e=>{process.stderr.write(e.stack);process.exitCode=1}));
function element(name){
 const data=new Set(), selectors={};
 return {name,value:'',style:{},files:[],_text:'',children:[],hidden:false,
   set textContent(x){this._text=String(x);this.children=[]},
   get textContent(){return this._text+this.children.map(x=>typeof x==='string'?x:x.textContent).join('')},
   replaceChildren(...items){this._text='';this.children=items},
   append(...items){this.children.push(...items)},
   focus(){this.focused=true},scrollIntoView(){this.scrolled=true},
   setAttribute(k,v){this[k]=v},showModal(){this.open=true},close(){this.open=false},
   click(){return this.onclick?.()},querySelector(k){return selectors[k]??=element(k)},
   classList:{add:x=>data.add(x),remove:x=>data.delete(x),toggle:(x,v)=>v?data.add(x):data.delete(x),contains:x=>data.has(x)},
   selectors};
}
async function main({page,response,answer,document:doc}){
 const ids=Object.fromEntries([...page.matchAll(/\bid=["']([^"']+)["']/g)].map(m=>[m[1],element(m[1])]));
 assert.ok(ids.run&&ids.doc&&ids.answer&&ids.guide&&ids.details);
 ids.run.firstElementChild=element('caption');
 const panels=['doc','answer'].map(id=>{const x=element('panel');x.selectors.textarea=ids[id];return x});
 const instance={getElementById:id=>ids[id],createElement:element,
   querySelectorAll:k=>{assert.equal(k,'.panel');return panels},addEventListener(k,f){this[k]=f}};
 const script=page.match(/<script>([\s\S]+?)<\/script>/)[1];
 let calls=0,ok=true,later=null,submitted;
 const env={document:instance,confirm:()=>true,TextDecoder,Intl,matchMedia:()=>({matches:true}),
   fetch:async(path,params)=>{
     assert.equal(path,'/verify'); assert.equal(params.method,'POST');calls++;
     submitted=JSON.parse(params.body);if(later)await later;
     return {ok,json:async()=>ok?response:{error:'Проверка ввода'}}}};
 vm.runInNewContext(script,env,{timeout:3000});
 await ids.run.click();assert.equal(calls,0);assert.ok(ids.error.textContent.length);
 ids.help.click();assert.equal(ids.guide.open,true);ids.guide.querySelector('button').click();assert.equal(ids.guide.open,false);
 ids.example.click();assert.ok(ids.answer.value&&ids.doc.value);
 const file=panels[1].querySelector('input');
 function fileInput(bytes){file.files=[{size:bytes.length,arrayBuffer:async()=>bytes}];return file.onchange()}
 await fileInput(Uint8Array.from([0xff]));assert.ok(ids.error.textContent);
 await fileInput(new TextEncoder().encode('\ufeff'+answer));assert.equal(ids.answer.value,answer);
 await fileInput(new Uint8Array(0).fill(0));assert.equal(ids.answer.value,'');
 ids.doc.value=doc;ids.doc.oninput();ids.answer.value=answer;ids.answer.oninput();
 await ids.run.click();assert.deepEqual(submitted,{answer,document:doc});assert.equal(ids.run.disabled,false);
 assert.equal(ids.report.hidden,false);assert.equal(ids.annotated.textContent,answer);
 assert.equal(ids.details.children.length,response.spans.length);assert.ok(ids.facts.textContent.includes('Риск ответа'));
 let marks=ids.annotated.children.filter(x=>x.name==='mark');
 response.spans.forEach((s,i)=>assert.equal(marks[i].textContent,Array.from(answer).slice(s.start,s.end+1).join('')));
 if(marks.length){marks[0].onkeydown({key:'Enter',preventDefault(){}});assert.ok(ids.details.children[0].classList.contains('active'))}
 const actual=marks.length;
 let restore;
 later=new Promise(resolve=>restore=resolve);
 const task=ids.run.click();ids.answer.value='Изменено.';ids.answer.oninput();restore();await task;later=null;
 assert.equal(ids.report.hidden,true);
 ok=false;await ids.run.click();assert.equal(ids.error.textContent,'Проверка ввода');
 ids.answer.value='я'.repeat(2000001);ids.answer.oninput();await ids.run.click();assert.equal(calls,3);
 assert.equal(ids.report.hidden,true);panels[1].querySelector('.clear').click();assert.equal(ids.answer.value,'');
 // Independent control of inclusive Unicode offsets even for a detector response with no marks.
 ok=true;response={...response,spans:[{start:1,end:2,risk:.5,confidence:.5,type:'entity'}]};
 ids.answer.value='x😀ёя';ids.answer.oninput();await ids.run.click();
 assert.equal(ids.annotated.children.find(x=>x.name==='mark').textContent,'😀ё');
 assert.equal(ids.annotated.textContent,'x😀ёя');
 console.log(JSON.stringify({node:process.version,actual_marks:actual,inclusive_unicode:true,
   file_utf8:true,invalid_file:true,length_check:true,stale_ignored:true,server_error:true,
   unchanged_app_script:true,simulated_controls:true,network:false,layout_tested:false}));
}
