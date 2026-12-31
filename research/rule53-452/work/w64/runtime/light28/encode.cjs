'use strict';
// L28A. Offline single-process compressor. Input/output framing is local to the packer.
// Emitted ZIP members use only RFC 1951 dynamic Huffman blocks and a 32768-byte history.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const zlib = require('node:zlib');
const LB = [3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258];
const LE = [0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0];
const DB = [1,2], DE = [0,0];
for (let k=0;k<14;k++) for (let i=0;i<2;i++) {
  DB.push(1+((2+i)<<k)); DE.push(k);
}
const LC = new Uint16Array(259), DC = new Uint8Array(32769);
for (let i=0;i<LB.length;i++) LC.fill(i+257,LB[i],LB[i+1]);
for (let i=0;i<DB.length;i++) DC.fill(i,DB[i],DB[i+1]);
// DC is a distance alphabet, LC a literal/length alphabet. A match is packed as D*512+L.
const OD=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15];
class Bits {
  constructor(){this.bytes=[]; this.live=0; this.buf=0;}
  add(x,n){
    this.buf|=x<<this.live; this.live+=n;
    while(this.live>=8){this.bytes.push(this.buf&255); this.buf>>>=8; this.live-=8;}
  }
  size(){return this.bytes.length*8+this.live;}
  append(b){for(const x of b.bytes)this.add(x,8);this.add(b.buf,b.live);}
  finish(){if(this.live)this.bytes.push(this.buf); return Buffer.from(this.bytes);}
}
// Canonical bit-reversed Huffman codes. Weight scaling bounds tree depth exactly.
function tree(freq,maxLen){
  const weights=Array.from(freq);
  if(!weights.some(Boolean))weights[0]=1;
  for(;;){
    const q=[];
    for(let i=0;i<weights.length;i++)if(weights[i])q.push([weights[i],i,[i]]);
    const size=new Uint8Array(weights.length),code=new Uint16Array(weights.length);
    if(q.length===1)size[q[0][1]]=1;
    q.sort((a,b)=>b[0]-a[0]||b[1]-a[1]);
    while(q.length>1){
      const a=q.pop(),b=q.pop(), list=a[2].concat(b[2]), sum=a[0]+b[0];
      for(const i of list)size[i]++;
      let p=q.length;
      while(p && q[p-1][0]<sum)p--;
      q.splice(p,0,[sum,Math.min(a[1],b[1]),list]);
    }
    if(Math.max(...size)>maxLen){
      for(let i=0;i<weights.length;i++)weights[i]=Math.ceil(weights[i]/2);
      continue;
    }
    let h=0;
    for(let bits=1;bits<=maxLen;bits++){
      h*=2;
      for(let i=0;i<size.length;i++)if(size[i]===bits){
        let n=h++,rev=0;
        for(let j=0;j<bits;j++){rev=(rev<<1)|(n&1);n>>>=1;}
        code[i]=rev;
      }
    }
    assert(h<=1<<maxLen);
    return {size,code};
  }
}
function send(b,t,k){assert(t.size[k]); b.add(t.code[k],t.size[k]);}
function block(tokens,last){
  const lc=new Uint32Array(286), dc=new Uint32Array(30);
  lc[256]=1;
  for(const x of tokens){if(x<256)lc[x]++;else{lc[LC[x&511]]++;dc[DC[x>>>9]]++;}}
  const lt=tree(lc,15),dt=tree(dc,15);
  let nl=286,nd=30;
  while(nl>257&&!lt.size[nl-1])nl--;
  while(nd>1&&!dt.size[nd-1])nd--;
  const seq=[...lt.size.subarray(0,nl),...dt.size.subarray(0,nd)];
  const reps=[],hf=new Uint32Array(19);
  function push(k,v=0,b=0){reps.push([k,v,b]);hf[k]++;}
  for(let i=0;i<seq.length;){
    const x=seq[i++];let n=1;
    while(i<seq.length&&seq[i]===x){i++;n++;}
    if(x===0){
      while(n>=11){let r=Math.min(n,138);push(18,r-11,7);n-=r;}
      if(n>=3){push(17,n-3,3);n=0;}
    }else{
      push(x);n--;
      while(n>=3){let r=Math.min(n,6);push(16,r-3,2);n-=r;}
    }
    while(n-->0)push(x);
  }
  const ht=tree(hf,7);
  let nh=19;
  while(nh>4&&!ht.size[OD[nh-1]])nh--;
  const b=new Bits();
  b.add(last?1:0,1); b.add(2,2);
  b.add(nl-257,5);b.add(nd-1,5);b.add(nh-4,4);
  for(let i=0;i<nh;i++)b.add(ht.size[OD[i]],3);
  for(const [k,v,n] of reps){send(b,ht,k);b.add(v,n);}
  for(const x of tokens){
    if(x<256)send(b,lt,x);
    else{
      const l=x&511,d=x>>>9,ky=LC[l]-257,kd=DC[d];
      send(b,lt,ky+257); b.add(l-LB[ky],LE[ky]);
      send(b,dt,kd); b.add(d-DB[kd],DE[kd]);
    }
  }
  send(b,lt,256);
  return {bits:b,lc,dc,lt,dt};
}
// Prefix chains. All matches are byte-compared, including overlapping matches.
function matchTable(s){
  const n=s.length,first=new Uint32Array(n+1),pairs=[];
  const widths=[3,4,8,16,32,64,128,256];
  const shift=n<8192?18:n<65536?15:13;
  const heads=widths.map(()=>new Int32Array(1<<(32-shift)));
  const prev=widths.map(()=>new Int32Array(n));
  const which=new Uint8Array(259);
  for(let k=0;k<widths.length;k++)which.fill(k,widths[k]);
  const words=new Uint32Array(n+4);
  for(let i=0;i<n-3;i++)words[i]=s[i]|s[i+1]<<8|s[i+2]<<16|s[i+3]<<24;
  for(let i=0;i<n;i++){
    first[i]=pairs.length;
    const max=Math.min(n-i,258);
    if(max<3)continue;
    let h=s[i]|s[i+1]<<8|s[i+2]<<16;
    for(let k=0;k<widths.length&&widths[k]<=max;k++){
      if(k)h=Math.imul(h^words[i+widths[k]-4],0x45d9f3b)^(h>>>16);
      const ix=Math.imul(h,0x9e3779b1)>>>shift;
      prev[k][i]=heads[k][ix];heads[k][ix]=i+1;
    }
    const lo=Math.max(0,i-32768);
    let k=0,j=prev[0][i]-1,best=2;
    for(let a=0;j>=lo&&a<192;a++){
      if(s[j+best]===s[i+best]&&s[j]===s[i]){
        let l=1;
        while(l<max&&s[j+l]===s[i+l])l++;
        if(l>best){
          best=l; pairs.push(((i-j)<<9)|l);
          if(l===max)break;
          const q=which[l+1];
          if(q>k){
            // A hash of length l+1 cannot be resumed from j unless j shares l+1 bytes.
            k=q;const stop=j;
            j=prev[k][i]-1;
            while(j>=stop)j=prev[k][j]-1;
            continue;
          }
        }
      }
      j=prev[k][j]-1;
    }
  }
  first[n]=pairs.length;
  return {first,pairs:Uint32Array.from(pairs)};
}
function greedy(s,t){
  const tokens=[],pos=[];
  for(let i=0;i<s.length;){
    pos.push(i);
    const j=t.first[i+1];
    let q=j>t.first[i]?t.pairs[j-1]:0;
    if(q&&i+1<s.length){
      const k=t.first[i+2];
      if(k>j&&(t.pairs[k-1]&511)>(q&511)+1)q=0;
    }
    if(q){tokens.push(q);i+=q&511;}
    else tokens.push(s[i++]);
  }
  pos.push(s.length);
  return {tokens,pos};
}
// Split where two entropy estimates plus independent header costs beat one.
// Shortest path on a sparse grid over greedy LZ tokens. Costs of extra bits cancel.
function split(tokens){
  const n=tokens.length;
  if(n<450)return [0,n];
  const stride=Math.max(144,Math.ceil(n/460));
  const cuts=[0];
  for(let i=stride;i<n-90;i+=stride)cuts.push(i);
  cuts.push(n);
  const xlog=new Float64Array(n+1);
  for(let i=1;i<=n;i++)xlog[i]=i*Math.log2(i);
  const price=new Float64Array(cuts.length),from=new Uint32Array(cuts.length);
  price.fill(Infinity);price[0]=0;
  for(let j=1;j<cuts.length;j++){
    const f=new Uint32Array(316);
    let e=0,d=0,used=0;
    for(let i=j-1;i>=0;i--){
      for(let k=cuts[i];k<cuts[i+1];k++){
        const x=tokens[k],a=x<256?x:LC[x&511],v=f[a]++;
        if(!v)used++;
        e+=xlog[v+1]-xlog[v];
        if(x>=256){
          const b=286+DC[x>>>9],w=f[b]++;
          if(!w)used++;
          e+=xlog[w+1]-xlog[w];d++;
        }
      }
      const p=price[i]+xlog[cuts[j]-cuts[i]]+xlog[d]-e+168+3.15*used;
      if(p<price[j]){price[j]=p;from[j]=i;}
    }
  }
  const path=[];
  for(let j=cuts.length-1;j;j=from[j])path.push(cuts[j]);
  path.push(0);return path.reverse();
}
function costs(f,h,useTree){
  const sum=f.reduce((a,b)=>a+b,0), base=Math.log2(sum+1);
  return Float64Array.from(f,(x,i)=>x?(useTree?h.size[i]:Math.max(1,base-Math.log2(x))):Math.max(4,base+0.5));
}
function refine(s,t,start,end,source,byLength){
  const lc=costs(source.lc,source.lt,byLength),dc=costs(source.dc,source.dt,byLength);
  const len=new Float64Array(259);
  for(let i=3;i<=258;i++)len[i]=lc[LC[i]]+LE[LC[i]-257];
  for(let i=0;i<30;i++)dc[i]+=DE[i];
  const min=new Float64Array(end-start+1), choice=new Uint32Array(end-start);
  const {first,pairs}=t;
  for(let i=end-1;i>=start;i--){
    const ix=i-start;
    let price=min[ix+1]+lc[s[i]],pick=s[i],a=3;
    for(let p=first[i];p<first[i+1]&&a<=end-i;p++){
      const r=pairs[p],d=r>>>9,last=Math.min(end-i,r&511),extra=dc[DC[d]];
      for(;a<=last;a++){
        const cost=min[ix+a]+len[a]+extra;
        if(cost<price){pick=(d<<9)|a;price=cost;}
      }
    }
    min[ix]=price;choice[ix]=pick;
  }
  const out=[];
  for(let i=0;i<choice.length;){const x=choice[i];out.push(x);i+=x<256?1:x&511;}
  return out;
}
function compress(s){
  assert(s.length<4<<20);
  const t=matchTable(s),{tokens,pos}=greedy(s,t),cuts=split(tokens);
  const out=new Bits();
  for(let j=1;j<cuts.length;j++){
    const start=cuts[j-1],end=cuts[j],last=j===cuts.length-1;
    let x=block(tokens.slice(start,end),last),best=x;
    for(let r=0;r<3;r++){
      const pass=refine(s,t,pos[start],pos[end],x,r===2);
      x=block(pass,last);
      if(x.bits.size()<best.bits.size())best=x;
    }
    out.append(best.bits);
  }
  const raw=out.finish();
  assert(zlib.inflateRawSync(raw,{maxOutputLength:s.length+1}).equals(s));
  return raw;
}
const data=fs.readFileSync(0),res=[];
for(let i=0;i<data.length;){
  const n=data.readUInt32LE(i);i+=4;
  assert(i+n<=data.length&&n<=4<<20);
  const blob=compress(data.subarray(i,i+n));i+=n;
  const h=Buffer.alloc(4);h.writeUInt32LE(blob.length);res.push(h,blob);
}
fs.writeFileSync(1,Buffer.concat(res));
