"""Keep the existing page, controls and geometry. Bound intrinsic row size and text allocations."""
import hashlib
BASE='8d7047fcecc16031d78cb6dfb12e517ed0390e9c8ca1bd9dc75a685a037ca1a2'
HELPERS=r'''function pointReader(answer){
 let count=0,offset=0;
 function advance(end){
  const from=offset;
  while(count<end&&offset<answer.length){
   offset+=answer.codePointAt(offset)>0xffff?2:1;
   count++
  }
  if(count!==end)throw new RangeError('Выход за границы ответа');
  return answer.slice(from,offset)
 }
 return {advance,rest:()=>answer.slice(offset)}
}
function appendResult(parent,s){
 // Break the render buffer at existing whitespace only. Never add, remove or replace text.
 if(s.length<=32768){parent.append(s);return}
 const fragment=document.createDocumentFragment();
 let pos=0;
 while(pos<s.length){
  let end=pos+16384;
  if(end<s.length){
   const space=s.lastIndexOf(' ',end-1), lf=s.lastIndexOf('\n',end-1);
   end=Math.max(space,lf)+1;
   if(end<=pos+8192){
    end=s.indexOf(' ',pos+16384)+1;
    if(!end)end=s.length
   }
  }else end=s.length;
  fragment.append(el('span',s.slice(pos,end),'run64'));
  pos=end
 }
 parent.append(fragment)
}
'''
def build(source):
    assert hashlib.sha256(source).hexdigest()==BASE
    old=source.decode('utf8')
    new=old
    def change(before,after):
        nonlocal new
        assert new.count(before)==1,before
        new=new.replace(before,after,1)
    change('.details{display:grid;gap:8px}', '.details{display:grid;gap:8px;grid-template-columns:minmax(0,1fr)}')
    change('.row{width:100%;', '.row{min-width:0;width:100%;')
    change('.row .quote{overflow:hidden;', '.row .quote{min-width:0;overflow:hidden;')
    change('function display(data,answer){',HELPERS+'function display(data,answer){')
    change('const points=Array.from(answer), marks=[],rows=[];let pos=0;','const points=pointReader(answer), marks=[],rows=[];')
    change("""  const text=points.slice(span.start,span.end+1).join('');
  output.append(points.slice(pos,span.start).join(''));pos=span.end+1;
  const mark=el('mark',text);""","""  appendResult(output,points.advance(span.start));
  const text=points.advance(span.end+1);
  const mark=el('mark','');appendResult(mark,text);""")
    change("output.append(points.slice(pos).join(''));","appendResult(output,points.rest());")
    assert old[old.index('</style>'):old.index('<script>')]==new[new.index('</style>'):new.index('<script>')]
    compile(new,'spanver/web.py','exec')
    return new.encode('utf8')
