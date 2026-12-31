'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict'),vm=require('node:vm');
const html=fs.readFileSync(process.argv[2],'utf8');
const body=html.slice(html.indexOf('function pointReader('),html.indexOf('function display(data,answer){'));
assert.ok(body.length>400&&body.includes('appendResult('));
function render(){
  return {parts:[],append(part){this.parts.push(part)},get textContent(){return this.parts.map(q=>typeof q==='string'?q:q.textContent).join('')}}
}
const ctx={document:{createDocumentFragment:render},el:(tag,text,cls)=>({tag,textContent:text,className:cls})};
vm.runInNewContext(body,ctx,{timeout:1500});
let cases=0,reads=0,sourceLength=0;
for(const s of ['Вставка 🚋 с ответом\nна следующей строке','Å🧾中文','Кран № 17 🚋 осмотрен и допущен. '.repeat(5400),'🚋'.repeat(46000),'а'.repeat(17000)+'\n'+'🍁'.repeat(30000)]){
  sourceLength+=s.length;
  const pts=Array.from(s),n=pts.length,reader=ctx.pointReader(s);
  const parent=render();
  let pos=0;
  for(const j of [0,1,2,Math.floor(n/2),n-1,n]){
    if(j<pos)continue;
    const t=reader.advance(j);
    assert.equal(t,pts.slice(pos,j).join(''));
    ctx.appendResult(parent,t);
    reads++;pos=j;
  }
  ctx.appendResult(parent,reader.rest());
  assert.equal(parent.textContent,s);
  const unsplit=render();
  ctx.appendResult(unsplit,s);
  assert.equal(unsplit.textContent,s);
  cases++;
}
assert.throws(()=>ctx.pointReader('🚋').advance(2));
assert.throws(()=>{const a=ctx.pointReader('🚋');a.advance(1);a.advance(0)});
console.log(JSON.stringify({node:process.version,cases,reads,sourceLength,rejects:2,browser:false}));
