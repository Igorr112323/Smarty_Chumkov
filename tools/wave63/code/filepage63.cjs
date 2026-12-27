'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const pw=path.join(process.env.PW_DIR63,'playwright');
const {chromium}=require(pw);
const assert=require('node:assert/strict');
const home='http://localhost:8765',uri=home+'/verify';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const cp=s=>{let n=0;for(const c of s)n++;return n};
const store=(file,d)=>fs.writeFileSync(file,JSON.stringify(d),{flag:'wx'});
const counters={external:0,posts:0,crashes:0};
async function main(job){
 const browser=await chromium.launch({headless:true,executablePath:process.env.WEBENGINE63,
    downloadsPath:path.resolve('downloads'),
    args:['--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-component-update',
      '--disable-default-apps','--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost']});
 try{
  const context=await browser.newContext({serviceWorkers:'block',locale:'ru-RU',acceptDownloads:true,
    reducedMotion:'reduce',viewport:{width:1440,height:900}});
  await context.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.origin!==home){counters.external++;return route.abort()}
    if(u.href===uri)counters.posts++;
    return route.continue();
  });
  const page=await context.newPage();
  page.on('pageerror',()=>counters.crashes++);
  page.setDefaultTimeout(180000);
  const verify=page.locator('#run'), doc=page.locator('#doc'), answer=page.locator('#answer');
  const input=page.locator('.panel input[type=file]'),msg=page.locator('#error'),report=page.locator('#report');
  const start=async()=>{
    const loaded=await page.goto(home+'/',{waitUntil:'domcontentloaded'});
    assert.equal(loaded.status(),200);
    assert.equal(hash(await loaded.body()),job.page);
    assert.equal(await input.count(),2);
  };
  const previous=job.valid;
  const receipt={browser:browser.version(),pw:require(path.join(pw,'package.json')).version,negative:[],valid:[]};
  for(const idx of [0,1]){
    for(const [key,record] of Object.entries(job.invalid)){
      await start();
      const before=counters.posts,file='invalid-'+key+'.txt';
      assert.equal(hash(fs.readFileSync(file)),record.sha);
      await input.nth(idx).setInputFiles(path.resolve(file));
      await msg.waitFor({state:'visible'});
      await page.waitForFunction(()=>document.querySelector('#error').textContent.length>0);
      const target=idx===0?doc:answer;
      const q={mode:'file',field:idx===0?'document':'answer',name:key,bytes:record.bytes,
        reason:await msg.textContent(),unchanged:(await target.inputValue())==='',
        posts:counters.posts-before,hidden:!(await report.isVisible())};
      store('invalid-'+idx+'-'+key+'.json',q);
      receipt.negative.push(q);
    }
    for(const [key,s] of [['empty',''],['space',' \t ']]){
      await start();
      const before=counters.posts;
      await doc.fill(idx===0?s:'К утру склад закрыт.');
      await answer.fill(idx===1?s:'К утру склад закрыт.');
      await verify.click();
      const q={mode:'text',field:idx===0?'document':'answer',name:key,bytes:Buffer.byteLength(s),
        reason:await msg.textContent(),unchanged:((await (idx===0?doc:answer).inputValue())===s),
        posts:counters.posts-before,hidden:!(await report.isVisible())};
      store('invalid-'+idx+'-'+key+'.json',q);
      receipt.negative.push(q);
    }
  }
  for(const [i,record] of previous.entries()){
    await start();
    const before=counters.posts;
    const q={label:record.label,files:{},errors:counters.crashes};
    const strings={};
    for(const [idx,key] of ['document','answer'].entries()){
      const locator=idx===0?doc:answer;
      const file=record.label+'-'+key+(idx===0?'.md':'.txt');
      const sig=record[key];
      assert.equal(hash(fs.readFileSync(file)),sig.source);
      await input.nth(idx).setInputFiles(path.resolve(file));
      await page.waitForFunction(k=>document.getElementById(k).value.length!==0||document.getElementById('error').textContent.length!==0,idx===0?'doc':'answer');
      const s=await locator.inputValue();
      strings[key]=s;
      const tray=await page.locator('.tray span').nth(idx).textContent();
      q.files[key]={hash:hash(s),length:cp(s),counter:Number(tray.replace(/\D/g,'')),error:await msg.textContent()};
    }
    const ready=page.waitForResponse(r=>r.url()===uri&&r.request().method()==='POST',{timeout:210000});
    if(i%2===0)await verify.click();
    else await page.keyboard.press('Control+Enter');
    const result=await ready;
    const body=result.request().postDataJSON();
    q.input=Object.keys(body).length===2&&body.answer===strings.answer&&body.document===strings.document;
    q.status=result.status();
    const raw=await result.body();
    fs.writeFileSync(record.label+'-api.json',raw,{flag:'wx'});
    await page.waitForFunction(()=>!document.getElementById('run').disabled);
    const api=JSON.parse(raw.toString('utf8'));
    q.api=hash(raw);
    q.report=await report.isVisible();
    if(q.status===200&&q.report){
      const n=api.spans.length,points=Array.from(strings.answer);
      const dom=await page.evaluate(()=>{
        const top=document.getElementById('annotated');
        const rows=Array.from(document.querySelectorAll('#details > .row'),b=>[b.children[2].textContent,b.children[3].textContent]);
        const marks=Array.from(document.querySelectorAll('#annotated mark'),e=>e.textContent);
        return {all:top.textContent,rows,marks,notice:!document.getElementById('limitNote').hidden,
             heading:document.getElementById('result').textContent};
      });
      q.n=n;
      q.rows=dom.rows.length;
      q.marks=dom.marks.length;
      q.whole=dom.all===strings.answer;
      q.heading=Number(dom.heading.replace(/\D/g,''))===n;
      q.notice=dom.notice;
      q.match=api.spans.slice(0,200).every((r,j)=>{
        const text=points.slice(r.start,r.end+1).join('');
        const range='Позиция '+(r.start+1)+(r.start===r.end?'':'–'+(r.end+1));
        return dom.marks[j]===text && dom.rows[j]?.[0]===text&&dom.rows[j]?.[1]?.replace(/([0-9])[\u00a0\u202f ](?=[0-9])/g,'$1')===range;
      });
      q.rowClick=null;q.keyClick=null;
      if(q.rows&&q.marks){
        const right=page.locator('#details > .row').last();
        const first=page.locator('#annotated mark').first();
        await right.click();
        q.rowClick=await page.locator('#annotated mark.active:last-of-type').count()===1 && await page.locator('#details > .row.active:last-child').count()===1;
        await first.focus();
        await page.keyboard.press('Enter');
        q.keyClick=await page.locator('#annotated mark.active:first-of-type').count()===1 && await page.locator('#details > .row.active:first-child').count()===1;
      }
      const dl=page.waitForEvent('download');
      await page.locator('#save').click();
      const download=await dl;
      q.filename=download.suggestedFilename();
      const fname=record.label+'-save.json';
      await download.saveAs(path.resolve(fname));
      const saved=fs.readFileSync(fname);
      q.export=hash(saved);
      q.complete=JSON.stringify(JSON.parse(saved.toString('utf8')))===JSON.stringify(api);
      q.exported=JSON.parse(saved.toString('utf8')).spans.length;
      await page.locator('.panel button.clear').first().click();
      q.reset=!await report.isVisible()&&(await doc.inputValue())===''&&await page.locator('#details > .row').count()===0&&await page.locator('#annotated mark').count()===0;
    }
    q.errors=counters.crashes-q.errors;
    q.posts=counters.posts-before;
    store(record.label+'-state.json',q);
    receipt.valid.push(q);
  }
  await context.close();
  receipt.summary=counters;
  store('summary.json',receipt);
  console.log(JSON.stringify(receipt));
 }finally{await browser.close()}
}
main(JSON.parse(fs.readFileSync(0,'utf8'))).catch(e=>{console.error(e.name,e.message?.slice(0,260),String(e.stack).split('\n').filter(s=>s.includes('filepage63.cjs:')).join('\n'));process.exitCode=1})
