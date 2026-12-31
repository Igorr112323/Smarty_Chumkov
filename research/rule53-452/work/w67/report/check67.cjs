'use strict'
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict')
const name=path.resolve(__dirname,'../../../outputs/wave67/index.html')
const bytes=fs.readFileSync(name)
assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),process.argv[2])
const page=bytes.toString('utf8')
assert(!/<(?:script|img|iframe|link)[^>]*\s(?:src|href)\s*=/i.test(page))
const script=page.split('<script>')[1].split('</script>')[0]
const elements={}
function elem(id,init=''){
 const e={id,value:init,callbacks:Object.create(null),disabled:false,addEventListener(key,fn){this.callbacks[key]=fn}}
 elements[id]=e
 return e
}
for(const [id,v] of [['part','val'],['method','452'],['fold','sum'],['group','all'],['summary',''],['reset',''],['rows','']])elem(id,v)
let options={}
for (const [_,id,body] of page.matchAll(/<select id="([^"]+)">([\s\S]*?)<\/select>/g)){
 const values=Array.from(body.matchAll(/<option value="([^"]+)"/g),r=>r[1])
 options[id]=values
 elements[id].options=values.map(value=>({value,disabled:false}))
}
assert.deepEqual(Object.values(options).map(x=>x.length),[4,7,7,5])
let body=page.split('<tbody id="rows">')[1].split('</tbody>')[0]
let rows=Array.from(body.matchAll(/<tr ([^>]+)>(.*?)<\/tr>/g),m=>{
 const dataset=Object.fromEntries(Array.from(m[1].matchAll(/data-(\w+)="([^"]+)"/g),k=>k.slice(1,3)))
 const vars=Array.from(m[2].matchAll(/<td(?: class="[^"]*")?>([^<]*)<\/td>/g),x=>x[1])
 assert.equal(vars.length,14)
 assert.equal(dataset.pass,vars[12]==='Да'?'1':'0')
 return {dataset,hidden:m[1].includes('hidden'),vars}
})
assert.equal(rows.length,1036)
assert.equal(rows.filter(x=>!x.hidden).length,14)
elements.rows.children=rows
vm.runInNewContext(script,{document:{getElementById(id){return elements[id]}}},{timeout:1000})
let n=0
for(let p of options.part)for(let m of options.method)for(let f of options.fold)for(let g of options.group){
 Object.assign(elements.part,{value:p})
 elements.method.value=m;elements.fold.value=f;elements.group.value=g
 elements.group.callbacks.change()
 const mk=p==='val'&&!['all','452','rule53'].includes(m)?'452':m
 const fk=p==='val'?'sum':f
 const matches=rows.filter(x=>{const v=x.dataset
 return [v.part,'all'].includes(p)&&[v.method,'all'].includes(mk)&&[v.fold,'all'].includes(fk)&&[v.group,'all',v.pass==='0'?'fail':null].includes(g)})
 const chosen=rows.filter(x=>!x.hidden)
 assert.equal(chosen.length,matches.length)
 assert(matches.every((row,i)=>row===chosen[i]))
 const failed=matches.filter(t=>t.dataset.pass==='0').length
 if(chosen.length)assert.deepEqual(elements.summary.textContent.match(/\d+/g).map(Number),[matches.length,matches.length-failed,failed])
 else assert(elements.summary.textContent.includes('нет'))
 if(p==='val'&&mk==='rule53'&&g==='M')assert.equal(failed,2)
 if(p==='val'&&mk==='452'&&g==='M')assert.equal(failed,4)
 if(p==='val'&&g==='D')assert.equal(failed,0)
 n++
}
elements.reset.callbacks.click()
assert.equal(rows.filter(x=>!x.hidden).length,14)
assert.equal(rows.filter(x=>!x.hidden&&x.dataset.pass==='0').length,5)
console.log('Filter states',n,'matrix rows',rows.length,'offline verified')
