'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict');
const pw=path.join(process.env.PW_DIR63,'playwright');
const {chromium}=require(pw);
const home='http://localhost:8765', url=home+'/verify';
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
async function layout(job){
 const browser=await chromium.launch({headless:true,executablePath:process.env.WEBENGINE63,
  args:['--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-component-update',
    '--disable-default-apps','--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost']});
 try{
  const context=await browser.newContext({serviceWorkers:'block',locale:'ru-RU',acceptDownloads:false,
       reducedMotion:'reduce',viewport:{width:390,height:844}});
  let external=0,posts=0,crashes=0;
  await context.route('**/*',async route=>{
    const u=new URL(route.request().url());
    if(u.origin!==home){external++;return route.abort()}
    if(u.href===url)posts++;
    return route.continue()
  });
  const page=await context.newPage();
  page.setDefaultTimeout(20000);
  page.on('pageerror',()=>{crashes++});
  const loaded=await page.goto(home+'/',{waitUntil:'domcontentloaded'});
  assert.equal(loaded.status(),200);
  assert.equal(hash(await loaded.body()),job.page);
  const doc=page.locator('#doc'),ans=page.locator('#answer'),button=page.locator('#run');
  const output=[],screens=[];
  for(const [i,a,d] of job.cases){
    await page.setViewportSize({width:390,height:844});
    await doc.fill(d);
    await ans.fill(a);
    const done=page.waitForResponse(r=>r.url()===url&&r.request().method()==='POST');
    await button.click();
    const rep=await done, input=rep.request().postDataJSON();
    assert.equal(rep.status(),200);
    assert.deepEqual(input,{answer:a,document:d});
    const text=await rep.text();
    await page.locator('#report').waitFor({state:'visible'});
    await page.locator('#run:enabled').waitFor({state:'visible'});
    assert.equal(await page.locator('#annotated').textContent(),a);
    const values=[];
    for(const width of job.widths){
      await page.setViewportSize({width,height:width===1440?900:844});
      const info=await page.evaluate(()=>{
        const box=sel=>{
          const element=document.querySelector(sel);
          if(!element)return null;
          const g=element.getBoundingClientRect();
          return {left:g.x,right:g.right,width:g.width,scroll:element.scrollWidth,client:element.clientWidth}
        };
        const grid=getComputedStyle(document.querySelector('#details'));
        const row=document.querySelector('#details > .row');
        const quote=document.querySelector('#details > .row > .quote');
        const right=sel=>Math.max(0,...Array.from(document.querySelectorAll(sel),q=>q.getBoundingClientRect().right));
        const keys=['#report','#annotated','#facts','#details','#details > .row','#details > .row > .quote','.editors'];
        return {view:innerWidth,page:document.documentElement.scrollWidth,grid:grid.display,track:grid.gridTemplateColumns,
          rowMin:row?getComputedStyle(row).minWidth:'',white:quote?getComputedStyle(quote).whiteSpace:'',
          boxes:keys.map(box),rowRight:right('#details > .row'),quoteRight:right('#details > .row > .quote'),
          count:document.querySelectorAll('#details > .row').length};
      });
      assert.equal(info.view,width);
      if(i===job.example && [390,600,1440].includes(width)){
        await page.locator('#report').scrollIntoViewIfNeeded();
        const file='page-'+width+'.png';
        const photo=await page.screenshot({path:file,fullPage:false});
        screens.push({i,width,file,sha:hash(photo)});
      }
      values.push(info);
    }
    output.push({i,text,values})
  }
  await context.close();
  assert.equal(external,0);
  assert.equal(crashes,0);
  assert.equal(posts,job.cases.length);
  console.log(JSON.stringify({posts,external,crashes,browser:browser.version(),playwright:require(path.join(pw,'package.json')).version,output,screens}))
 }finally{await browser.close()}
}
layout(JSON.parse(fs.readFileSync(0,'utf8'))).catch(e=>{console.error(e.name,e.message?.slice(0,203),String(e.stack).split('\n').filter(s=>s.includes('layoutprobe63.cjs:')).join('\n'));process.exitCode=1})
