// Local report validation. Run the rendering functions in a minimal memory-only DOM.
'use strict'
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm')
const crypto=require('node:crypto'),sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const base=path.resolve(__dirname)
assert.equal(base,path.normalize('F:/Smarty_Chumkov_work/work/w66/report'))
const code=fs.readFileSync(path.join(base,'view66.js'),'utf8')
assert.equal(sha(code),'434ea63cee0f46f0bd512a827b33079cbd145296e9d9d642bcb99ed2423aea45')
const [tag,hash]=process.argv.slice(2)
const metrics=['coverage','one','iou','tokens','answers','tokens_fpr','answers_fpr','audit_fpr']
const refs=['coverage','one','iou','tokens','answers','audit']
const criteria='D1 1:1 IoU D2 D3 D4 D5 D6 M1 M2 M3 M4 M5 M6'.split(' ')
const schema=['v7','gkf'],folds=['0','1','2','3','4','sum']
let payload=null
if(tag==='static'){
  assert(!hash)
  const names={'nested-statement':'тест','fixed-statement':'копия','rule53':'контроль'}
  const all=[],interval=[]
  const counts=Object.fromEntries(refs.map(n=>[n,{precision:'2/3',recall:'4/5',TP:'4',FP:'2',FN:'1',TN:'0'}]))
  const thresholds=Object.fromEntries(criteria.map(k=>[k,{threshold:'1/2',passed:k==='M1'?'0':'1',needed_at_same_denominator:k==='M1'?'1':'0'}]))
  for(const method of Object.keys(names)) for(const scheme of schema){
    for(const part of ['T','C'])for(const fold of folds)all.push({
      method,part,scheme,fold,counts,thresholds,choice:'0',pairs:'12',predicted:'13',type_correct:'1',type_denominator:'4',outside:'0',D:'6',M:'5',
      ...Object.fromEntries(metrics.map(k=>[k,'8/11']))})
    for(const metric of metrics)interval.push({method,scheme,metric,lower:'0',upper:'1',value:'8/11',delta:'0/1',delta_lower:'-1',delta_upper:'1'})
  }
  payload={names,folds:all,ci:interval}
}else{
  assert(/^y\d+$/.test(tag)&&/^[0-9a-f]{64}$/.test(hash))
  const dir=path.resolve(base,'../../../outputs/wave66/quality',tag)
  const raw=fs.readFileSync(path.join(dir,'index.html'),'utf8')
  assert.equal(sha(raw),hash)
  const parts=[...raw.matchAll(/<script[^>]*>([\s\S]*?)<\/script>/g)]
  assert.equal(parts.length,2);assert.equal(parts[1][1],code)
  for(const link of raw.matchAll(/<a href="([^"]+)"/g)){
    const p=path.resolve(dir,link[1]);assert(p.startsWith('F:\\Smarty_Chumkov_work\\'));assert(fs.statSync(p).isFile())
  }
  payload=JSON.parse(parts[0][1])
  assert.equal(payload.folds.length,432)
}
const objects={}
function field(id){
  if(!objects[id])objects[id]={value:'',innerHTML:'',textContent:'',hidden:false,events:{},addEventListener(e,fn){this.events[e]=fn}}
  return objects[id]
}
field('study').textContent=JSON.stringify(payload)
for(const [id,initial]of Object.entries({name:'nested-statement',part:'T',choice:'v7-sum',shape:'precise'}))field(id).value=initial
const env={document:{getElementById:field}}
vm.runInNewContext(code,env,{timeout:5000})
function testRow(){
  const table=field('folds').innerHTML,bottom=field('detail').innerHTML
  assert.equal(table.match(/<tr /g).length,12)
  assert.equal(bottom.match(/<tr>/g).length,8)
  assert.equal((table.match(/aria-pressed="true"/g)||[]).length,1)
  assert(!/undefined|NaN|Infinity/.test(bottom+table))
  assert.equal(field('uncertainty').hidden,field('part').value==='C'||!field('choice').value.endsWith('-sum'))
  if(!field('uncertainty').hidden)assert.equal(field('ci').innerHTML.match(/<tr>/g).length,8)
}
let updates=0
for(const method of Object.keys(payload.names))for(const part of ['C','T'])for(const shape of ['precise','decimal']){
  field('name').value=method;field('part').value=part;field('shape').value=shape
  field('shape').events.change()
  for(const scheme of schema)for(const fold of folds){
    const key=scheme+'-'+fold
    field('folds').events.click({target:{closest:sel=>({dataset:{key}})}})
    testRow();updates++
    assert.equal(field('choice').value,key)
  }
}
console.log(tag,updates,'renderings verified, no browser or service')
