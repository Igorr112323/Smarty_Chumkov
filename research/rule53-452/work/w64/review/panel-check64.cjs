"use strict";
const path=require("path"),fs=require("fs"),crypto=require("crypto"),assert=require("node:assert/strict");
const {pathToFileURL}=require("node:url");
const wp=process.env.WORK64, op=process.env.OUT64;
assert.ok(wp.toLowerCase().startsWith("f:\\smarty_chumkov_work\\"));
assert.ok(op.toLowerCase().startsWith("f:\\smarty_chumkov_work\\"));
for(const key of ["TMP","TEMP"])assert.ok(process.env[key].toLowerCase().startsWith("f:\\"));
const {chromium}=require(path.join(wp,"clients","deps","node_modules","playwright"));
const sha=p=>crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
const [label,tag]=process.argv.slice(2);
for (const s of [label,tag])assert.match(s,/^[a-z0-9-]+$/);
const doc=path.join(op,label,"index.html"),manifest=path.join(op,label,"manifest.json");
const expected=JSON.parse(fs.readFileSync(manifest,"utf8"));
assert.equal(expected.files["index.html"],sha(doc));
const folder=path.join(wp,"review","panel-check",tag);
fs.mkdirSync(folder,{recursive:true});
assert.ok(fs.readdirSync(folder).length===0);
const url=pathToFileURL(doc).href;
async function main(){
 const browser=await chromium.launch({executablePath:process.env.WEBENGINE63,headless:true,args:["--disable-background-networking","--no-first-run","--disable-extensions","--disable-sync","--disable-default-apps","--disable-gpu"]});
 const result={manifest:sha(manifest),file:sha(doc),checked:sha(__filename),version:browser.version(),external:0,errors:0};
 try{
   const context=await browser.newContext({offline:true,acceptDownloads:false,locale:"ru-RU",viewport:{width:1380,height:970}});
   const page=await context.newPage();
   page.setDefaultTimeout(30000);
   await context.route("**/*",route=>{if(route.request().url()===url)return route.continue();result.external++;return route.abort()});
   page.on("pageerror",ex=>{result.errors++;console.error(ex.name,ex.message.slice(0,90))});
   await page.goto(url,{waitUntil:"load"});
   await page.locator("#summary tbody tr").first().waitFor();
   await page.screenshot({path:path.join(folder,"desktop.png")});
   const checked=await page.evaluate(()=>{
     const node=id=>document.getElementById(id);
     let a=0,g=0,count=0,grids=0;
     for(const [name,panels] of Object.entries(db.table)){
       for(const [s,xs] of Object.entries(panels)){
         for(const v of xs){
          if(v.length!==25)throw Error("vector");
          for(let i=0;i<8;i++){
             const j=[0,4,8,12,16,12,16,20][i];
             const exact=i<5?2*v[j]/Math.max(1,2*v[j]+v[j+1]+v[j+2]):v[j+1]/Math.max(1,v[j+1]+v[j+3]);
             if(score(v,i)!==exact)throw Error("rate");
             a++;
          }
          for(const [rid,k,b,m] of rules){
             let r=check(v,[rid,k,b,m]);
             if(r.ok!==(k<5?score(v,k)>=b/m:score(v,k)<=b/m))throw Error("gate "+rid);
             g++;
          }
          count++;
         }
         grids++;
       }
     }
     return {rows:count,fractions:a,thresholds:g,grids,methods:Object.keys(db.table).length,
       selectors:Array.from(node("tier").options,x=>x.value),entry:db.entry,caption:node("caption").textContent};
   });
   assert.equal(checked.rows,expected.rows);assert.equal(checked.methods,expected.methods);
   assert.equal(checked.fractions,8*checked.rows);assert.equal(checked.thresholds,14*checked.rows);
   result.metrics=checked;
   let actions=0;
   for (const group of checked.selectors){
     await page.selectOption("#tier",group);
     const options=await page.locator("#name option").evaluateAll(z=>z.map(x=>x.value));
     for(const name of [options[0],options.at(-1)]){
       await page.selectOption("#name",name);
       const panels=await page.locator("#scope option").evaluateAll(z=>z.map(x=>x.value));
       for(const panel of panels){
         await page.selectOption("#scope",panel);
         if(panel!=="val"){
            await page.locator('#folds button[data-i="1"]').click();
            assert.equal(await page.inputValue("#fold"),"1");
            assert.equal(await page.locator("#bands").isVisible(),false);
            await page.selectOption("#fold","5");
         }
         assert.equal(await page.locator("#summary tbody tr").count(),14);
         assert.equal(await page.locator("#pr tbody tr").count(),6);
         if((panel==="val"||panel.endsWith(".T"))&&await page.locator("#bands").isVisible()){
            await page.selectOption("#resample","pairs");
            assert.equal(await page.locator("#ciData tbody tr").count(),8);
            await page.selectOption("#resample","components");
         }
         assert.equal((await page.innerText("#caption")).startsWith(name+" ·"),true);
         actions++;
       }
     }
   }
   await page.locator("#shortcut button").first().click();
   await page.setViewportSize({width:390,height:844});
   await page.screenshot({path:path.join(folder,"mobile.png")});
   const view=await page.evaluate(()=>({width:document.documentElement.clientWidth,body:document.documentElement.scrollWidth,
       table:document.querySelector("#summary").scrollWidth,invalid:/NaN|undefined|Infinity/.test(document.body.innerText)}));
   assert.equal(view.invalid,false);assert.ok(view.width>=view.body);
   assert.equal(result.errors,0);assert.equal(result.external,0);
   result.actions=actions;result.mobile=view;
   fs.writeFileSync(path.join(folder,"complete.json"),JSON.stringify(result,null,2)+"\n",{flag:"wx"});
   console.log(JSON.stringify(result));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e.name,e.message.slice(0,400));process.exitCode=1});
