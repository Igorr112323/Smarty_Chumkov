'use strict';
// Local verification of the unmodified app in a real Chromium. All inputs are invented.
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict');
const pw=path.join(process.env.PW_DIR63,'playwright');
const {chromium}=require(pw);
const version=require(path.join(pw,'package.json')).version;
const origin='http://localhost:8765', checkUrl=origin+'/verify';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const names={number:'Число или дата',temporal:'Время',entity:'Название',contradiction:'Противоречие',omission:'Пропуск',scope:'Уточнение',unsupported_addition:'Нет опоры'};
const pct=new Intl.NumberFormat('ru-RU',{style:'percent',maximumFractionDigits:1});
const plain=new Intl.NumberFormat('ru-RU');
const lf=x=>x.replace(/\r\n?/g,'\n');
const inView=(a,s)=>Array.from(a).slice(s.start,s.end+1).join('');
const number=n=>plain.format(n);
function display(a,raw){
  const spans=[...raw.spans].sort((a,b)=>a.start-b.start).slice(0,200);
  const rows=spans.map((s,i)=>{
    const address=s.start===s.end?number(s.start+1):number(s.start+1)+'–'+number(s.end+1);
    return [String(i+1),names[s.type]||'Сверить',inView(a,s),'Позиция '+address,
            'Риск '+pct.format(s.risk),'Уверенность '+pct.format(s.confidence)];
  });
  return {marks:spans.map(s=>inView(a,s)),rows,facts:[pct.format(raw.answer_risk),pct.format(raw.ai_share)]};
}
function equal(a,b){return JSON.stringify(a)===JSON.stringify(b)}
async function run(job){
  assert.ok([390,1440].includes(job.width));
  const browser=await chromium.launch({headless:true,executablePath:process.env.WEBENGINE63,
      args:['--disable-background-networking','--disable-sync','--no-default-browser-check','--disable-component-update',
            '--disable-default-apps','--no-first-run','--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost']});
  try {
    const context=await browser.newContext({serviceWorkers:'block',locale:'ru-RU',acceptDownloads:false,
      reducedMotion:'reduce',viewport:{width:job.width,height:job.width===390?844:900}});
    let outside=0,posts=0,errors=0;
    await context.route('**/*',async route=>{
      const url=new URL(route.request().url());
      if(url.origin!==origin){outside++;return route.abort()}
      if(url.href===checkUrl)posts++;
      return route.continue()
    });
    const page=await context.newPage();
    page.setDefaultTimeout(20000);
    page.on('pageerror',()=>{errors++});
    const first=await page.goto(origin+'/',{waitUntil:'domcontentloaded'});
    assert.equal(first.status(),200);
    assert.equal(sha(await first.body()),job.page);
    const doc=page.locator('#doc'),answer=page.locator('#answer'),submit=page.locator('#run');
    let feedback=[];
    for(const [i,ar,dr] of job.rows){
      const a=lf(ar),d=lf(dr),before=errors;
      await doc.fill(dr);
      await answer.fill(ar);
      const event=page.waitForResponse(r=>r.url()===checkUrl && r.request().method()==='POST');
      if(i%2)await submit.click();else await answer.press('Control+Enter');
      const returned=await event, code=returned.status(),payload=returned.request().postDataJSON();
      const sameInput=payload.answer===a && payload.document===d && Object.keys(payload).length===2;
      if(code!==200){
        feedback.push({i,code,sameInput,errors:errors-before});
        continue;
      }
      const text=await returned.text(), r=JSON.parse(text),target=display(a,r);
      await page.locator('#report').waitFor({state:'visible'});
      await page.locator('#run:enabled').waitFor({state:'visible'});
      const seen=await page.evaluate(()=>{
        const q=t=>document.querySelector(t);
        const many=(sel,fn)=>Array.from(document.querySelectorAll(sel),fn);
        return {
          view:innerWidth,w:document.documentElement.scrollWidth,answer:q('#annotated').textContent,
          marks:many('#annotated mark',n=>n.textContent),
          rows:many('#details > *',n=>Array.from(n.children,c=>c.textContent)),
          facts:many('#facts b',n=>n.textContent).slice(0,2),
          note:q('#limitNote').hidden,author:q('#facts').textContent.includes('Авторство неизвестно.')
        }
      });
      feedback.push({i,code,sameInput,text,whole:seen.answer===a,marks:equal(seen.marks,target.marks),
        rows:equal(seen.rows,target.rows),facts:equal(seen.facts,target.facts),note:seen.note===(r.spans.length<=200),author:seen.author,
        width:seen.view,overflow:seen.w-seen.view,errors:errors-before});
    }
    await context.close();
    assert.equal(outside,0);
    assert.equal(posts,job.rows.length);
    console.log(JSON.stringify({browser:browser.version(),pw:version,errors,outside,posts,width:job.width,feedback}));
  } finally {await browser.close()}
}
run(JSON.parse(fs.readFileSync(0,'utf8'))).catch(e=>{console.error(e.name,e.message?.slice(0,300),String(e.stack).split('\n').filter(s=>s.includes('formatpage63.cjs:')).join('\n'));process.exitCode=1})
