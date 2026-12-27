'use strict';
// Local-only, disposable end-to-end test. Real browser rendering. No changes to the page.
const path = require("node:path"), fs = require("node:fs");
const assert = require("node:assert/strict"), crypto = require("node:crypto");
const {chromium} = require(path.join(process.env.PW_DIR63,"playwright"));
const version = require(path.join(process.env.PW_DIR63,"playwright","package.json")).version;
const origin="http://localhost:8765", endpoint=origin+"/verify";
const hash = b=>crypto.createHash("sha256").update(b).digest("hex");
async function check(context,task,w,h,op) {
  const page=await context.newPage();
  page.setDefaultTimeout(15000);
  await page.setViewportSize({width:w,height:h});
  const exceptions=[];
  page.on("pageerror",e=>exceptions.push(e.name));
  const first=await page.goto(origin+"/",{waitUntil:"domcontentloaded"});
  assert.equal(first.status(),200);
  const body=hash(await first.body());
  assert.equal(body,task.page);
  const get=s=>page.locator(s);
  const sizes=async()=>page.evaluate(()=>({width:document.documentElement.scrollWidth,view:innerWidth,height:document.documentElement.scrollHeight}));
  const entry=await sizes();
  await get("#help").click();
  assert(await get("#guide").isVisible());
  await get("#guide button").first().click();
  assert(!(await get("#guide").isVisible()));
  await get("#run").click();
  assert(await get("#error").isVisible());
  await get("#example").click();
  assert((await get("#doc").inputValue()).length>0);
  assert((await get("#answer").inputValue()).length>0);
  await get("#answer").fill("");
  const file=get('.panel input[type="file"]').nth(1);
  await file.setInputFiles({name:"input.txt",mimeType:"text/plain",buffer:Buffer.from([255,254,240])});
  await get("#error").waitFor({state:"visible"});
  await file.setInputFiles({name:"answer.txt",mimeType:"text/plain",buffer:Buffer.from("\ufeff"+task.answer)});
  await page.waitForFunction(a=>document.getElementById("answer").value===a,task.answer);
  await get("#doc").fill(task.document);
  const done=page.waitForResponse(r=>r.url()===endpoint&&r.request().method()==="POST");
  if(op==="keyboard")await get("#answer").press("Control+Enter"); else await get("#run").click();
  const answer=await done;
  assert.equal(answer.status(),200);
  const raw=await answer.json();
  assert.equal(raw.meta.method,task.name);
  assert.equal(raw.meta.backend,"compact");
  assert.deepEqual(answer.request().postDataJSON(),{answer:task.answer,document:task.document});
  await get("#report").waitFor({state:"visible"});
  assert.equal(await get("#annotated").textContent(),task.answer);
  const marks=await get("#annotated mark").allTextContents();
  assert.deepEqual(marks,raw.spans.map(s=>Array.from(task.answer).slice(s.start,s.end+1).join("")));
  assert(marks.length>0);
  assert.equal(await get("#details > *").count(),marks.length);
  await get("#annotated mark").first().press("Enter");
  assert(await get("#details > *").first().evaluate(el=>el.classList.contains("active")));
  const report=await sizes();
  const screenshot=await page.screenshot({fullPage:true,path:"check-"+w+".png"});
  await get("#answer").fill("Изменение запроса.");
  assert(!(await get("#report").isVisible()));
  assert.equal(exceptions.length,0);
  await page.close();
  return {op,page:body,request:answer.status(),method:raw.meta.method,marks:marks.length,unicode:true,dialog:true,
    bom:true,invalid_file:true,keyboard_span:true,replaced:true,exceptions:exceptions.length,entry,report,
    no_overflow:report.width<=report.view&&entry.width<=entry.view,screen_sha:hash(screenshot)};
}
async function run(task){
  const browser=await chromium.launch({headless:true,chromiumSandbox:true,executablePath:process.env.WEBENGINE63,
    args:["--disable-background-networking","--disable-sync","--no-default-browser-check","--disable-component-update",
          "--disable-default-apps","--no-first-run","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE localhost"]});
  try {
    const ctx=await browser.newContext({serviceWorkers:"block",locale:"ru-RU",acceptDownloads:false,reducedMotion:"reduce"});
    let onlyLocal=true,requests=0;
    await ctx.route("**/*",async route=>{
      const url=new URL(route.request().url());
      if(url.origin!==origin){onlyLocal=false;return route.abort()}
      if(url.href===endpoint)requests++;
      return route.continue();
    });
    const observations=[];
    for (let [w,h,op] of [[1440,900,"keyboard"],[390,844,"button"]])observations.push(await check(ctx,task,w,h,op));
    await ctx.close();
    assert(onlyLocal);assert.equal(requests,2);
    console.log(JSON.stringify({browser:browser.version(),playwright:version,mock:false,onlyLocal,requests,observations}));
  }finally{await browser.close()}
}
run(JSON.parse(fs.readFileSync(0,"utf8"))).catch(e=>{console.error(e.name,e.message?.slice(0,350),String(e.stack).split("\n").filter(s=>s.includes("browser63.cjs:")).join("\n"));process.exitCode=1});
