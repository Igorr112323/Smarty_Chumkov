"use strict";
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url'),crypto=require('node:crypto');
const {chromium}=require(path.join(process.env.PW_DIR63,'playwright'));
const pw=require(path.join(process.env.PW_DIR63,'playwright','package.json')).version;
const hash=b=>crypto.createHash('sha256').update(b).digest('hex');
const s=process.argv[2];assert(/^v[0-9]+$/.test(s));
const root=path.join(process.env.WORK63,'publication','review',s);
assert(path.parse(root).root.toUpperCase()==='F:\\');
const file=path.join(root,'Review.html'),url=pathToFileURL(file).href;
async function main(){
  const bin=process.env.WEBENGINE63;
  assert.equal(hash(fs.readFileSync(bin)),'ce4635cd0e5dc0e21494542a701f347e91c1f1d821970578d97ed8df4ced50ef');
  const observer={browserSha:hash(fs.readFileSync(bin)),source:hash(fs.readFileSync(file)),runner:hash(fs.readFileSync(__filename)),playwright:pw,checks:[]};
  const browser=await chromium.launch({headless:true,chromiumSandbox:true,executablePath:bin,args:[
     '--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-component-update',
     '--disable-default-apps','--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND']});
  const net=[];
  const ctx=await browser.newContext({serviceWorkers:'block',locale:'ru-RU',acceptDownloads:false,reducedMotion:'reduce',offline:true});
  try{
    observer.browser=browser.version();
    await ctx.route('**/*',async route=>{
      const u=route.request().url();
      if(u!==url){net.push(u);return route.abort()}
      await route.continue();
    });
    for(const [width,height] of [[1440,980],[390,844],[768,960],[1120,965],[320,768]]){
      const page=await ctx.newPage(),errors=[];
      page.setDefaultTimeout(8000);
      await page.setViewportSize({width,height});
      page.on('pageerror',e=>{errors.push(e.message);console.log(e.name,e.message)});
      await page.goto(url,{waitUntil:'domcontentloaded'});
      assert.equal(await page.getAttribute('body','data-ready'),'yes');
      assert.equal(await page.getAttribute('body','data-records'),'7384');
      assert.equal(await page.locator('#method option').count(),299);
      assert.equal(await page.locator('#method').inputValue(),'Q-18651');
      assert.equal(await page.locator('#sample').inputValue(),'val');
      assert.equal(await page.locator('#control').inputValue(),'zip-0.2.3+rule53');
      const first=async()=>page.locator('#matrix tbody tr:first-child td').allTextContents();
      assert.deepEqual(await first(),['25','15','24','—','25/40','25/49','50/89','—']);
      const layout=async()=>await page.evaluate(()=>({
        inner:window.innerWidth,width:document.documentElement.scrollWidth,
        inside:[...document.querySelectorAll('.metric span,.mini span,.mini b,.key span,.caption>span')].filter(x=>x.scrollWidth>x.clientWidth+1).map(v=>v.textContent),
        columns:[...document.querySelectorAll('.scroll')].map(s=>s.scrollWidth-s.clientWidth)
      }));
      const initial=await layout();
      if([1440,390,1120,320].includes(width)){
        const screen=await page.screenshot({fullPage:true});
        fs.writeFileSync(path.join(root,'screen'+width+'.png'),screen,{flag:'wx'});
      }
      await page.locator('#switches button').nth(1).click();
      assert((await first()).includes('64/99'));
      await page.locator('#sample').selectOption('gkfT');
      assert.equal(await page.locator('#control').inputValue(),'ref61-rule53');
      assert((await first()).includes('232/403'));
      await page.locator('#splits tr[data-fold="3"] button').click();
      assert.equal(await page.locator('#fold').inputValue(),'3');
      await page.locator('#method').selectOption('cross-family');
      await page.locator('#sample').selectOption('gkfC');
      await page.locator('#fold').selectOption('4');
      const nested=await layout();
      await page.locator('#method').selectOption('zip-0.2.3');
      assert(await page.locator('#fold').isDisabled());assert(!(await page.locator('#breakdown').isVisible()));
      await page.locator('#reset').click();
      assert((await first()).includes('50/89'));
      assert.equal(await page.locator('#method').inputValue(),'Q-18651');
      if(width===1440){
        observer.recount=await page.evaluate(()=>{
          let registered=0,folds=0;
          const sel=key=>document.querySelector('#'+key);
          const set=(key,v)=>{sel(key).value=v;sel(key).dispatchEvent(new Event('change',{bubbles:true}));};
          const input=JSON.parse(document.querySelector('#payload').textContent);
          for(const [id,p] of Object.entries(input.data)){
            set('method',id);
            if(sel('method').value!==id)throw new Error(id);
            registered++;
            for(const [sample,collection] of Object.entries(p)){
              set('sample',sample);
              for(const [fold,q] of Object.entries(collection)){
                set('fold',fold);
                const cells=[...document.querySelectorAll('#matrix tbody tr')].flatMap(row=>[...row.querySelectorAll('td')].slice(0,4).map(t=>t.textContent==='—'?null:Number(t.textContent)));
                if(cells.length!==24||cells.some((n,i)=>n!==q[4][i]))throw new Error(id+' counters');
                if(sel('status').classList.contains('good')!==!!q[3])throw new Error(id+' gate');
                if(sel('control').value===id)throw new Error(id+' reference');
                folds++;
              }
            }
          }
          return {registered,folds};
        });
        assert.deepEqual(observer.recount,{registered:299,folds:7384});
      }
      assert.equal(errors.length,0);
      observer.checks.push({width,height,initial,nested,errors});
      console.log(width,initial,nested);
      await page.close();
    }
    observer.onlyLocal=net.length===0;
    assert(observer.onlyLocal);
    fs.writeFileSync(path.join(root,'browser.json'),JSON.stringify(observer,null,2)+'\n',{flag:'wx'});
    console.log('OK',observer.recount);
  }finally{await ctx.close();await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
