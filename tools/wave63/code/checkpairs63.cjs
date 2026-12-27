'use strict';
const assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs'),crypto=require('node:crypto');
const {pathToFileURL}=require('node:url');
const {chromium}=require(path.join(process.env.PW_DIR63,'playwright'));
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const name=process.argv[2];assert(/^view[1234]$/.test(name));
const dir=path.join(process.env.WORK63,'publication','contrasts',name);
const out=path.join(dir,process.argv[3]||'check1');
assert(path.dirname(out)===dir && path.parse(out).root==='F:\\');
fs.mkdirSync(out);
const file=path.join(dir,'Contrast.html'),url=pathToFileURL(file).href;
const bin=process.env.WEBENGINE63;
assert.equal(hash(bin),'ce4635cd0e5dc0e21494542a701f347e91c1f1d821970578d97ed8df4ced50ef');
const audit={runner:hash(__filename),page:hash(file),binary:hash(bin),checks:[],
    playwright:require(path.join(process.env.PW_DIR63,'playwright','package.json')).version};
async function main(){
 const net=[];
 const browser=await chromium.launch({headless:true,chromiumSandbox:true,executablePath:bin,args:[
   '--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-component-update',
   '--disable-default-apps','--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND']});
 audit.browser=browser.version();
 try{
  const ctx=await browser.newContext({serviceWorkers:'block',locale:'ru-RU',acceptDownloads:false,reducedMotion:'reduce',offline:true});
  await ctx.route('**/*',async route=>{
     const u=route.request().url();if(u!==url){net.push(u);return route.abort()}await route.continue();
  });
  for(const [width,height] of [[1440,1000],[840,920],[768,960],[390,844],[320,768]]){
   const errors=[],page=await ctx.newPage();
   page.on('pageerror',e=>errors.push(e.message));
   page.setDefaultTimeout(9500);
   await page.setViewportSize({width,height});
   await page.goto(url);
   await page.evaluate(()=>document.fonts.ready);
   assert.deepEqual(errors,[]);
   assert.equal(await page.locator('button.cell').count(),64);
   assert.equal(await page.locator('button.cell[aria-pressed="true"]').count(),1);
   assert.equal(await page.locator('article').count(),2);
   if(width!==768 && width!==840)await page.screenshot({path:path.join(out,'preview-'+width+'.png'),fullPage:true});
   const flags=await page.evaluate(()=>{
     const tests=[],bad=[];
     const get=id=>document.getElementById(id);
     const choose=(id,value)=>{get(id).value=value;get(id).dispatchEvent(new Event('change'))};
     const overflow=()=>document.documentElement.scrollWidth>window.innerWidth;
     for(const key of ['base','rule53','D','Q','E2']){
       choose('model',key);
       const actual=Array.from(document.querySelectorAll('.cell')).reduce((s,c)=>s+Number(c.textContent),0);
       const n=Number(document.querySelector('.stat strong').firstChild.textContent);
       tests.push([key,n,actual]);
       for(let i=0;i<8;i++)for(let j=0;j<8;j++){
         get('g'+i+'f'+j).click();
         if(Number(get('topic').value)!==i||Number(get('form').value)!==j||get('position').textContent!=='1 из 12'){
           bad.push('invalid selection')
         }
         if(document.querySelectorAll('#side-by-side tbody tr').length!==5)bad.push('missing version');
         const p=Array.from(document.querySelectorAll('article .output>p:not(.coords)')).map(el=>el.textContent);
         if(p.length!==2 || p[0]!==p[1]|| p[0]!==document.querySelector('.answer p').textContent)bad.push('different answers')
         if(j===7||j===6){
           const full=Array.from(document.querySelectorAll('.full'));
           if(full.length!==2||full.some(t=>t.textContent.length<=24000||t.textContent.includes('§')))bad.push('missing long form')
         }
         if(document.querySelectorAll('.cards .marked').length===0)bad.push('no truth');
         if(overflow())bad.push('horizontal overflow');
       }
     }
     return {tests,bad,checked:5*8*8,computed:5*9*9,doc:document.documentElement.scrollWidth};
   });
   assert.deepEqual(flags.bad,[]);
   assert.deepEqual(flags.tests,[['base',262,262],['rule53',90,90],['D',173,173],['Q',348,348],['E2',348,348]]);
   await page.locator('#next').click();
   assert.equal(await page.locator('#position').innerText(),'2 из 12');
   await page.locator('#prev').click();
   await page.locator('#prev').click();
   assert.equal(await page.locator('#position').innerText(),'12 из 12');
   await page.locator('article summary').first().click();
   assert(await page.locator('.full').first().isVisible());
   await page.selectOption('#topic','1');await page.selectOption('#form','3');
   await page.selectOption('#site','4');await page.selectOption('#bit','1');
   assert.equal(await page.locator('#position').innerText(),'10 из 12');
   assert.equal(await page.locator('#g1f3').getAttribute('aria-pressed'),'true');
   await page.locator('.details summary').click();
   assert(await page.locator('table.compare').isVisible());
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
   await page.selectOption('#form','0');await page.selectOption('#topic','0');await page.selectOption('#site','0');
   if(width===1440||width===390)await page.screenshot({path:path.join(out,'second-'+width+'.png'),fullPage:true});
   assert.deepEqual(errors,[]);
   audit.checks.push({width,height,nav:true,expansion:true,...flags});
   console.log('Checked',width,flags.checked,flags.computed);
   await page.close()
  }
  await ctx.close();
 }finally{await browser.close()}
 assert.deepEqual(net,[]);
 audit.noNetwork=true;
 fs.writeFileSync(path.join(out,'verified.json'),JSON.stringify(audit,null,2)+'\n',{flag:'wx'});
 console.log('Contrast audit',hash(path.join(out,'verified.json')));
}
main().catch(e=>{console.error(e);process.exitCode=1});
