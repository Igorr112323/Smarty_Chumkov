"use strict";
const fs=require("node:fs"),path=require("node:path"),sha=b=>require("crypto").createHash("sha256").update(b).digest("hex");
const vm=require("node:vm"),assert=require("node:assert/strict"),home=__dirname;
assert.match(home,/^F:\\Smarty_Chumkov_work\\work\\w64\\webcompat$/i);
const app=fs.readFileSync(path.join(home,"web.py"),"utf8");
const meta=JSON.parse(fs.readFileSync(path.join(home,"build.json"),"utf8"));
assert.equal(sha(app),meta.web);
const ctx={};
vm.runInNewContext(app.slice(app.indexOf("function pointReader("),app.indexOf("function display(data,answer){")),ctx,{timeout:1200});
const samples=["","😺","a😺b","р😀эё","👨‍👩‍👧‍👦 и сло́во\r\n\n\r©️","字 👁️‍🗨️ 東京\n  ","Т.\n   𐌰   ё","👣".repeat(2048),"👣".repeat(2049)];
for(const n of [4095,4096,4097,12022,65536,290113])samples.push("🦄"+"ц".repeat(n-6)+" 🌕 ");
samples.push("А😀".repeat(1000000));
let sizes=[0,0],calls=0,invalid=0;
for (const s of samples){
 const list=Array.from(s);
 for (let mode=0;mode<3;mode++){
  const engine=ctx.spanReader(s);
  sizes[Number(s.length>4096)]++;
  let prev=0,z=[];
  for(let i=0;i<200;i++){
    const lo=mode===0?prev:mode===1?Math.max(prev,Math.floor(list.length*i/200)):0;
    if (lo>=list.length||(mode===2&&i))break;
    const hi=mode===2?list.length-1:Math.min(list.length-1,lo+i%11);
    const [prefix,item]=engine.take({start:lo,end:hi});
    assert.equal(prefix,list.slice(prev,lo).join(""));
    assert.equal(item,list.slice(lo,hi+1).join(""));
    calls++;z.push(prefix,item);prev=hi+1;
  }
  z.push(engine.rest());assert.equal(z.join(""),s)
 }
 for(const [a,b] of [[-1,1],[0,list.length],[list.length,list.length+10],[.5,1],[0,NaN],[1,0]]){
  assert.throws(()=>ctx.spanReader(s).take({start:a,end:b}),e=>e.name==="RangeError");invalid++;
 }
 if(list.length>0){
   const rd=ctx.spanReader(s);rd.take({start:0,end:0});
   assert.throws(()=>rd.take({start:0,end:0}),e=>e.name==="RangeError");invalid++;
 }
}
const result={script:sha(fs.readFileSync(__filename)),build:sha(fs.readFileSync(path.join(home,"build.json"))),
   web:meta.web,tests:meta.tests,node:process.version,samples:samples.length,sizes,calls,invalid,longest:2000000,visual_source:"unchanged"};
fs.writeFileSync(path.join(home,"checked.json"),JSON.stringify(result,null,2)+"\n",{flag:"wx"});
console.log(result);
