"""Aggregate-only overlap against frozen TRAIN via fail-closed HTTP ZIP ranges.

Only EOCD, exact central directory, TRAIN local header, and compressed TRAIN
member bytes are requested. VAL/HELD payloads are never requested or opened.
No archive, dataset, candidate text, ID or signed storage URL is written/logged.
"""
import base64,csv,hashlib,io,json,os,struct,subprocess,time,unicodedata,urllib.request,urllib.error,zlib
from pathlib import Path
from tools import v7_ac_evidence_reader as r

ROOT=Path(__file__).resolve().parent.parent
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def signed_location():
    token=os.environ['GH_TOKEN'];req=urllib.request.Request('https://api.github.com/repos/Igorr112323/Smarty_Chumkov/actions/artifacts/15760945741/zip',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','User-Agent':'p57-overlap'})
    try:urllib.request.build_opener(NoRedirect()).open(req,timeout=30)
    except urllib.error.HTTPError as e:
        if e.code in (301,302,303,307,308):return e.headers['Location']
    raise RuntimeError('artifact redirect unavailable')

def interval(url,a,b,size):
    if not (0<=a<=b<size):raise ValueError('range out of bounds')
    for attempt in range(4):
        try:
            req=urllib.request.Request(url,headers={'Range':f'bytes={a}-{b}','User-Agent':'p57-overlap','Accept-Encoding':'identity'})
            with urllib.request.urlopen(req,timeout=60) as response:
                # Do not read body if server ignores Range or includes extra bytes.
                if response.status!=206 or response.headers.get('Content-Range')!=f'bytes {a}-{b}/{size}' or int(response.headers.get('Content-Length','-1'))!=b-a+1:raise ValueError('server lacks strict ranges')
                data=response.read(b-a+2)
                if len(data)!=b-a+1:raise ValueError('range length mismatch')
                return data
        except (OSError,urllib.error.URLError):
            if attempt==3:raise RuntimeError('range transport unavailable') from None
            time.sleep(2**attempt)
    raise RuntimeError('range unavailable')

def train_member():
    meta=r.gh_json('actions/artifacts/15760945741');assert meta['name']=='data-registry-47175887634' and not meta['expired'] and meta['workflow_run']['id']==47175887634
    size=meta['size_in_bytes'];url=signed_location();e=interval(url,size-22,size-1,size)
    if e[:4]!=b'PK\x05\x06':raise ValueError('no fixed EOCD; abort')
    sig,disk,start,n1,n2,cdsize,cdoff,clen=struct.unpack('<4s4H2IH',e)
    if disk or start or n1!=n2 or not n1 or clen or cdoff+cdsize!=size-22:raise ValueError('unsupported central directory')
    raw=interval(url,cdoff,cdoff+cdsize-1,size);entries=[];pos=0
    while pos<len(raw):
        if raw[pos:pos+4]!=b'PK\x01\x02' or pos+46>len(raw):raise ValueError('invalid central directory')
        fields=struct.unpack_from('<4s6H3I5H2I',raw,pos)
        _,vm,vn,flags,method,mt,md,crc,comp,uncomp,nlen,xlen,comment,disknum,internal,external,offset=fields
        name=raw[pos+46:pos+46+nlen].decode('utf8');pos+=46+nlen+xlen+comment
        if flags&1 or disknum or offset>=cdoff:raise ValueError('unsupported zip member')
        entries.append((name,flags,method,crc,comp,uncomp,offset))
    if len(entries)!=n1 or len({e[0] for e in entries})!=n1:raise ValueError('ambiguous archive')
    match=[x for x in entries if x[0]=='train.jsonl' or x[0].endswith('/train.jsonl')]
    if len(match)!=1:raise ValueError('train member missing or ambiguous')
    name,flags,method,crc,comp,uncomp,offset=match[0];head=interval(url,offset,offset+29,size)
    if head[:4]!=b'PK\x03\x04':raise ValueError('invalid train local header')
    h=struct.unpack('<4s5H3I2H',head);local_flags,local_method,nlen,xlen=h[2],h[3],h[-2],h[-1]
    if local_flags!=flags or local_method!=method or method not in (0,8):raise ValueError('train header mismatch')
    data_start=offset+30+nlen+xlen;end=data_start+comp
    if end>cdoff or any(offset<e[6]<end for e in entries if e[0]!=name):raise ValueError('overlapping entry')
    compressed=interval(url,data_start,end-1,size)
    data=zlib.decompress(compressed,-15) if method==8 else compressed
    if len(data)!=uncomp or zlib.crc32(data)&0xffffffff!=crc or hashlib.sha256(data).hexdigest()!='9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a':raise ValueError('train digest mismatch')
    return data,{'artifact_id':15760945741,'archive_size':size,'archive_metadata_digest':meta.get('digest'),'train_sha256':hashlib.sha256(data).hexdigest(),'member':name,'requested_only':'EOCD, central directory, train local fixed header, compressed train member','val_held_payload_requested':False}

def gh(path):
    for i in range(4):
        p=subprocess.run(['gh','api','-H','Accept: application/vnd.github.raw+json',path],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if p.returncode==0:return p.stdout
        if i==3:raise RuntimeError('public candidate unavailable')
        time.sleep(2**i)
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def keys(s):return {hashlib.sha256(s.encode()).hexdigest(),hashlib.sha256(norm(s).encode()).hexdigest()} if s else set()

def main():
    assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('GITHUB_EVENT_NAME')=='workflow_dispatch'
    raw,source=train_member();rows=[json.loads(x) for x in raw.splitlines() if x.strip()];assert len(rows)==2584
    docs=set();answers=set();ids=set()
    for row in rows:docs.update(keys(row.get('document_text','')));answers.update(keys(row.get('model_output','')));ids.add(str(row['pair_id']))
    assert len(ids)==2584;del raw,rows
    def count(data):
        z={'candidate_rows':len(data),'claim_vs_train_docs':0,'claim_vs_train_answers':0,'evidence_vs_train_docs':0,'evidence_vs_train_answers':0,'candidate_id_vs_train_id':None}
        hasids=any(x['ids'] for x in data);ev=any(x['evidence'] for x in data)
        if hasids:z['candidate_id_vs_train_id']=0
        if not ev:z['evidence_vs_train_docs']=z['evidence_vs_train_answers']=None
        for x in data:
            ck=keys(x['claim']);ek=set().union(*(keys(y) for y in x['evidence']))
            z['claim_vs_train_docs']+=bool(ck&docs);z['claim_vs_train_answers']+=bool(ck&answers)
            if ev:z['evidence_vs_train_docs']+=bool(ek&docs);z['evidence_vs_train_answers']+=bool(ek&answers)
            if hasids:z['candidate_id_vs_train_id']+=bool(set(x['ids'])&ids)
        return z
    b=gh('repos/Teplitsa/factbutcher-benchmark/contents/data/factbutcher_benchmark_v1.jsonl?ref=dataset-v1.0.0');assert hashlib.sha256(b).hexdigest()=='517e46b55d60df9cb8081646e126e47c88e7969bdc3219f4d5a14627abb7377f';f=[json.loads(l) for l in b.splitlines() if l.strip()];assert len(f)==423
    result={'FactButcher':count([{'claim':x['claim'],'evidence':[],'ids':[str(x['claim_id'])]} for x in f])};del b,f
    b=gh('repos/utahnlp/x-fact/contents/data/x-fact/zeroshot.tsv?ref=c58b1ea78753977528485469428ff356a4b837e4');assert hashlib.sha256(b).hexdigest()=='232bd633052a8b75e6046aba8cdd594737c27ddfa539a117d1b9ff3f9c080841'
    reader=csv.DictReader(io.StringIO(b.decode('utf8'),newline=''),delimiter='\t');x=[]
    for row in reader:
        if row['language'].strip().casefold() in ('ru','russian') and row['claim']:x.append({'claim':row['claim'],'evidence':[row.get('evidence_'+str(i),'') for i in range(1,6) if row.get('evidence_'+str(i),'')],'ids':[]})
    assert len(x)==434;result['X-FACT']=count(x);del b,x
    out={'source':source,'train_pairs':2584,'results':result,'limits':'Only approved v4 parent TRAIN; not complete all historic training or AI250; no protected answers or semantics; X-FACT IDs missing','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA']}
    payload=json.dumps(out,sort_keys=True,separators=(',',':'));p=ROOT/'out/p57-train-overlap.json';p.parent.mkdir(exist_ok=True);p.write_text(payload+'\n');print('::notice title=P57_TRAIN_OVERLAP_BASE64::'+base64.b64encode(payload.encode()).decode(),flush=True)
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('P57_STOP '+type(e).__name__,flush=True);raise SystemExit(1)
