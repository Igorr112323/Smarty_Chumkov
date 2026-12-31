'use strict';
/* This instrument talks exclusively to the local test instance. It never changes application source. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const binary=process.env.WEBENGINE63;
const pw=path.join(process.env.PW_DIR63,'playwright');
const {chromium}=require(pw);
const job=JSON.parse(fs.readFileSync('job.json','utf8'));
const origin='http://127.0.0.1:8765',endpoint=origin+'/verify';
const sha=data=>crypto.createHash('sha256').update(data).digest('hex');
const read=file=>fs.readFileSync(file);
const store=(file,q)=>fs.writeFileSync(file,JSON.stringify(q),{flag:'wx'});
const record=q=>fs.appendFileSync('progress.ndjson',JSON.stringify(q)+'\n');
const full=f=>path.join(job.inputs,f);
const pageErrors=[];
const counters={network:0,blocked:0,posts:0,crashes:0};
const nums=s=>Number(s.replace(/\D/g,''));
const pct=p=>new Intl.NumberFormat('ru-RU',{style:'percent',maximumFractionDigits:1}).format(p);
const texts={number:'Число или дата',temporal:'Время',entity:'Название',contradiction:'Противоречие',omission:'Пропуск',scope:'Уточнение',unsupported_addition:'Нет опоры'};
const digits=s=>s.replace(/([0-9])[\u00a0\u202f ](?=[0-9])/g,'$1');
const result={browser:null,playwright:require(path.join(pw,'package.json')).version,version:process.version,synthetic:true,service:origin,expected:job.tasks.length,invalid:[],submitted:[],failures:[],counters,pageErrors};
async function screen(context,w,h){
 const page=await context.newPage();
 await page.setViewportSize({width:w,height:h});
 page.on('pageerror',e=>pageErrors.push(e.name));
 page.on('crash',()=>{counters.crashes++;record({event:'tab-crash'})});
 page.setDefaultTimeout(125000);
 const r=await page.goto(origin+'/',{waitUntil:'domcontentloaded'});
 assert.equal(r.status(),200);
 assert.equal(sha(await r.body()),job.page);
 assert.equal(await page.locator('.panel input[type=file]').count(),2);
 return page
}
async function dimension(page){
 return page.evaluate(()=>{
  const html=document.documentElement, rows=Array.from(document.querySelectorAll('#details > .row'));
  const holder=document.getElementById('details').getBoundingClientRect();
  const outside=rows.map(r=>{const rect=r.getBoundingClientRect();return Math.max(0,rect.right-holder.right,holder.left-rect.left)});
  return {viewport:innerWidth,width:html.scrollWidth,height:html.scrollHeight,overflow:Math.max(0,html.scrollWidth-innerWidth),
   max_outside:Math.max(0,...outside)}
 })
}
async function negatives(context,spec){
 for (const [i,k] of ['document','answer'].entries()){
  for(const f of spec.invalid){
   const page=await screen(context,390,844);
   try{
    const before=counters.posts;
    const msg=page.locator('#error');
    const target=page.locator(i===0?'#doc':'#answer');
    const text=['blank','space'].includes(f.id);
    const blob=read(full(f.path));
    assert.equal(sha(blob),f.sha);
    if(text){
     await page.locator(i===0?'#answer':'#doc').fill('Сводка составлена в пятницу.');
     await target.fill(blob.toString('utf8'));
     await page.locator('#run').click()
    }else{
     await page.locator('.panel input[type=file]').nth(i).setInputFiles(full(f.path))
    }
    await msg.waitFor({state:'visible',timeout:15000});
    const val=await target.inputValue();
    const out={field:k,id:f.id,error:await msg.textContent(),posts:counters.posts-before,retained:val===(text?blob.toString('utf8'):''),hidden:!(await page.locator('#report').isVisible())};
    assert(out.error&&out.posts===0&&out.retained&&out.hidden);
    result.invalid.push(out)
   }finally{await page.close()}
  }
 }
}
async function single(context,spec,rec){
 const [id,w,h,action]=rec;
 const key=id+'-'+w;
 const row=spec.valid.find(t=>t.id===id);
 const stage=event=>record({key,event});
 const page=await screen(context,w,h);
 try{
  const atStart=counters.posts;
  const entry=await dimension(page);
  stage('loaded');
  const locate=selector=>page.locator(selector);
  const report=locate('#report');
  const left=locate('#doc'),right=locate('#answer');
  const submit=locate('#run');
  assert(!await report.isVisible());
  if(id==='literal'){
   await locate('#help').click();
   assert(await locate('#guide').isVisible());
   await locate('#guide button').first().click();
   assert(!await locate('#guide').isVisible())
  }
  const vals={};
  for (const [i,k] of ['document','answer'].entries()){
   const sig=row[k];
   const file=full(sig.path);
   const buf=read(file);
   assert.equal(sha(buf),sig.sha);
   vals[k]=buf.toString('utf8').replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n');
   assert.equal(sha(vals[k]),sig.ui_sha);
   await locate('.panel input[type=file]').nth(i).setInputFiles(file);
   await page.waitForFunction(name=>document.getElementById(name).value.length>0||document.getElementById('error').textContent.length>0,i===0?'doc':'answer');
   assert.equal(await locate('#error').textContent(),'');
   const real=await (i===0?left:right).inputValue();
   assert(sha(real)===sig.ui_sha);
   assert.equal(nums(await locate('.tray span').nth(i).textContent()),sig.ui_len)
  }
  stage('loaded-files');
  const done=page.waitForResponse(r=>r.url()===endpoint&&r.request().method()==='POST',{timeout:190000});
  if(action==='keyboard')await right.press('Control+Enter');else await submit.click();
  const raw=await done;
  stage('response-'+raw.status());
  assert.equal(raw.status(),200);
  const req=raw.request().postDataJSON();
  assert.equal(Object.keys(req).length,2);
  assert(req.answer===vals.answer&&req.document===vals.document);
  const reply=await raw.body();
  fs.writeFileSync(key+'-reply.json',reply,{flag:'wx'});
  const api=JSON.parse(reply.toString('utf8'));
  assert.equal(api.meta.method,job.routes[row.ui_reference]);
  assert.equal(api.meta.path,job.routes[row.ui_reference]);
  assert.equal(api.meta.rule_variant,job.rule_variant);
  assert.equal(api.meta.n_spans,api.spans.length);
  assert.equal(api.meta.backend,'compact');
  assert.equal(api.meta.answer_len,row.answer.ui_len);
  assert.equal(api.meta.doc_len,row.document.ui_len);
  await report.waitFor({state:'visible'});
  await page.waitForFunction(()=>!document.getElementById('run').disabled);
  stage('rendered');
  const view=await dimension(page);
  const dom=await page.evaluate(()=>{
   const top=document.getElementById('annotated');
   return {
    all:top.textContent, heading:document.getElementById('result').textContent,
    rows:Array.from(document.querySelectorAll('#details > .row'),x=>Array.from(x.children,c=>c.textContent)),
    marks:Array.from(document.querySelectorAll('#annotated mark'),x=>x.textContent),
    notice:!document.getElementById('limitNote').hidden,
    facts:Array.from(document.querySelectorAll('#facts b'),x=>x.textContent),
    warning:document.getElementById('facts').textContent.includes('Авторство неизвестно.')
   }
  });
  assert(dom.all===vals.answer);
  const n=api.spans.length;
  assert.equal(nums(dom.heading),n);
  assert.equal(dom.rows.length,Math.min(200,n));
  assert.equal(dom.marks.length,dom.rows.length);
  assert.equal(dom.notice,n>200);
  assert.equal(dom.facts[0],pct(api.answer_risk));
  assert.equal(dom.facts[1],pct(api.ai_share));
  assert(dom.warning);
  if(dom.rows.length){
   const points=Array.from(vals.answer);
   for(let i=0;i<dom.rows.length;i++){
    const s=api.spans[i];
    const text=points.slice(s.start,s.end+1).join('');
    const where='Позиция '+(s.start+1)+(s.start===s.end?'':'–'+(s.end+1));
    const actual=dom.rows[i];
    assert.equal(actual[0],String(i+1));
    assert.equal(actual[1],texts[s.type]);
    assert(actual[2]===text&&dom.marks[i]===text);
    assert.equal(digits(actual[3]),where);
    assert.equal(actual[4],'Риск '+pct(s.risk));
    assert.equal(actual[5],'Уверенность '+pct(s.confidence))
   }
   const marks=locate('#annotated mark'), rows=locate('#details > .row');
   await rows.last().click();
   const active=async item=>item.evaluate(x=>x.classList.contains('active'));
   assert(await active(marks.last())&&await active(rows.last()));
   await marks.first().focus();
   await page.keyboard.press('Enter');
   assert(await active(rows.first())&&await active(marks.first()));
   assert.equal(await locate('#annotated mark.active').count(),1)
  }
  stage('checked');
  const exportStarted=page.waitForEvent('download');
  await locate('#save').click();
  const downloaded=await exportStarted;
  assert.equal(downloaded.suggestedFilename(),'spanver.json');
  const fname=key+'-save.json';
  assert(!fs.existsSync(fname));
  await downloaded.saveAs(path.resolve(fname));
  const saved=read(fname);
  assert.deepEqual(JSON.parse(saved.toString('utf8')),api);
  stage('saved');
  let screenshot=null;
  if(['literal','wide','unicode'].includes(id)){
   const shot=await page.screenshot({fullPage:true,path:key+'.png'});
   screenshot=sha(shot)
  }
  await locate('.panel button.clear').first().click();
  assert.equal(await left.inputValue(),'');
  assert(!await report.isVisible());
  assert.equal(await locate('#details > .row').count(),0);
  assert.equal(await locate('#annotated mark').count(),0);
  assert.equal(counters.posts-atStart,1);
  const observed={id,key,reference:row.ui_reference,action,request:raw.status(),entry,view,unicode:true,full:true,screen:screenshot,
    total:n,visible:dom.rows.length,notice:dom.notice,keyboard:n>0,raw_sha:sha(reply),export_sha:sha(saved),exported:n,reset:true};
  result.submitted.push(observed);
  store(key+'-state.json',observed);
  stage('done')
 }finally{await page.close()}
}
async function main(){
 const spec=JSON.parse(read(full('spec.json')));
 assert.equal(sha(read(full('spec.json'))),job.input_sha);
 const browser=await chromium.launch({headless:true,chromiumSandbox:true,executablePath:binary,
  downloadsPath:path.resolve('downloads'),
  args:['--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-component-update',
      '--disable-default-apps','--no-first-run','--no-proxy-server','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1']});
 try{
  result.browser=browser.version();
  const ctx=await browser.newContext({locale:'ru-RU',serviceWorkers:'block',acceptDownloads:true,reducedMotion:'reduce'});
  await ctx.route('**/*',async route=>{
   let url=new URL(route.request().url());
   if(url.origin!==origin||!['/','/verify','/favicon.ico'].includes(url.pathname)||url.search||url.username||url.password||route.request().method()!==(url.pathname==='/verify'?'POST':'GET')){counters.blocked++;return route.abort()}
   counters.network++;
   if(url.href===endpoint)counters.posts++;
   return route.continue()
  });
  if(job.negative)await negatives(ctx,spec);
  for(const rec of job.tasks){
   try{await single(ctx,spec,rec)}
   catch(e){const failure={id:rec[0],width:rec[1],name:e.name,reason:e.message.slice(0,350),
       trace:String(e.stack).split('\n').filter(t=>t.includes('browser65.cjs:')).join('\n')};
    result.failures.push(failure);record({error:failure})}
  }
  await ctx.close();
  result.ok=result.failures.length===0&&counters.blocked===0&&counters.crashes===0&&pageErrors.length===0&&
     result.submitted.length===job.tasks.length&&counters.posts===job.tasks.length&&result.invalid.length===(job.negative?2*spec.invalid.length:0);
  store('result.json',result);
  if(!result.ok)process.exitCode=1
 }finally{await browser.close()}
}
main().catch(e=>{
 const err={error:e.message.slice(0,350),name:e.name,trace:String(e.stack).split('\n').filter(t=>t.includes('browser65.cjs:')).join('\n')};
 store('exception.json',{...err,observed:result});
 console.error(JSON.stringify(err));
 process.exitCode=1
})
