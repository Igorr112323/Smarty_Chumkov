'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict');
const pw=path.join(process.env.PW_DIR63,'playwright');
const {chromium}=require(pw);
const home='http://localhost:8765',uri=home+'/verify';
const digest=b=>crypto.createHash('sha256').update(b).digest('hex');
let state={external:0,requests:0,errors:0,crashes:0};
const job=JSON.parse(fs.readFileSync('spec.json','utf8'));
const event=(stage,extra={})=>fs.appendFileSync('steps.txt',JSON.stringify({stage,...state,...extra})+'\n');
async function main(){
 event('open');
 const browser=await chromium.launch({headless:true,executablePath:process.env.WEBENGINE63,
   downloadsPath:path.resolve('downloads'),args:['--disable-background-networking','--disable-sync',
     '--no-default-browser-check','--disable-component-update','--disable-default-apps','--disable-breakpad',
     '--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost']});
 try{
  const ctx=await browser.newContext({serviceWorkers:'block',locale:'ru-RU',acceptDownloads:true,
       reducedMotion:'reduce',viewport:{width:1440,height:900}});
  await ctx.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.origin!==home){state.external++;event('blocked');return route.abort()}
    if(u.href===uri){
      state.requests++;
      const d=route.request().postDataJSON();
      event('sent',{same:digest(d.document)===job.digest&&digest(d.answer)===job.digest});
    }
    return route.continue()
  });
  const page=await ctx.newPage();
  page.on('pageerror',()=>{state.errors++;event('pageerror')});
  page.on('crash',()=>{state.crashes++;event('crash')});
  page.setDefaultTimeout(180000);
  const res=await page.goto(home+'/',{waitUntil:'domcontentloaded'});
  assert.equal(res.status(),200);
  assert.equal(digest(await res.body()),job.page);
  event('loaded',{version:browser.version(),pw:require(path.join(pw,'package.json')).version});
  for(const [j,id] of ['doc','answer'].entries()){
    event(id+'-choose');
    await page.locator('.panel input[type=file]').nth(j).setInputFiles(path.resolve(id+(j===0?'.md':'.txt')));
    event(id+'-chosen');
    await page.waitForFunction(id=>document.getElementById(id).value.length!==0||document.getElementById('error').textContent.length!==0,id);
    const calc=await page.evaluate(async id=>{
      const t=document.getElementById(id);
      const s=t.value;
      const sum=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));
      const n=Number(t.closest('.panel').querySelector('.tray span').textContent.replace(/\D/g,''));
      return {counter:n,utf16:s.length,hash:Array.from(new Uint8Array(sum),x=>x.toString(16).padStart(2,'0')).join('')};
    },id);
    event(id+'-ready',calc);
    assert.equal(calc.hash,job.digest);
    assert.equal(calc.counter,job.length);
    assert.equal(calc.utf16,job.utf16);
  }
  event('submit');
  const ready=page.waitForResponse(r=>r.url()===uri&&r.request().method()==='POST');
  await page.locator('#run').click();
  const response=await ready;
  event('reply',{status:response.status()});
  const raw=await response.body();
  fs.writeFileSync('api.json',raw,{flag:'wx'});
  assert.equal(response.status(),200);
  await page.locator('#report').waitFor({state:'visible'});
  const restored=await page.evaluate(async ()=>{
    const s=document.getElementById('annotated').textContent;
    const sum=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));
    return Array.from(new Uint8Array(sum),x=>x.toString(16).padStart(2,'0')).join('')
  });
  event('report',{hash:restored});
  assert.equal(restored,job.digest);
  const started=page.waitForEvent('download');
  await page.locator('#save').click();
  const file=await started;
  assert.equal(file.suggestedFilename(),'spanver.json');
  await file.saveAs(path.resolve('save.json'));
  const exp=fs.readFileSync('save.json');
  event('download',{api:digest(raw),export:digest(exp)});
  assert.deepEqual(JSON.parse(exp.toString('utf8')),JSON.parse(raw.toString('utf8')));
  await page.locator('.panel button.clear').first().click();
  assert.equal(await page.locator('#report').isVisible(),false);
  assert.equal(await page.locator('#doc').inputValue(),'');
  event('cleared');
  await ctx.close();
  event('complete');
 } catch(e){
  event('failed',{kind:e.name,reason:/timeout/i.test(e.message)?'timeout':/crash/i.test(e.message)?'crash':/closed/i.test(e.message)?'closed':/assert/i.test(e.name)?'assert':'other',
      at:String(e.stack).match(/limitpage63\.cjs:(\d+)/)?.[1]||''});
  throw e;
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e.name,e.message?.slice(0,120));process.exitCode=1});
