"""P58 one-time authorized hash export. No protected content is logged or saved.

The user explicitly authorized opening exactly these sources for hashes. This is
not a detector measurement; rerunning after any protected open is forbidden.
"""
import base64,csv,gzip,hashlib,io,json,os,struct,subprocess,time,unicodedata,urllib.request,urllib.error,zlib
from pathlib import Path
from tools import v7_ac_evidence_reader as r
ROOT=Path(__file__).resolve().parent.parent
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw):return None

def signed_location(artifact):
    token=os.environ['GH_TOKEN'];req=urllib.request.Request('https://api.github.com/repos/Igorr112323/Smarty_Chumkov/actions/artifacts/'+str(artifact)+'/zip',headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','User-Agent':'p57-overlap'})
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

def extract_one(artifact,member,expected_sha,metadata_only=False):
    meta=r.gh_json('actions/artifacts/'+str(artifact));assert not meta['expired'] and meta['workflow_run']['id']==47175887634
    size=meta['size_in_bytes'];url=signed_location(artifact);e=interval(url,size-22,size-1,size)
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
    match=[x for x in entries if x[0]==member or x[0].endswith('/'+member)]
    if len(match)!=1:raise ValueError('selected member missing or ambiguous')
    if metadata_only:return True
    name,flags,method,crc,comp,uncomp,offset=match[0];head=interval(url,offset,offset+29,size)
    if head[:4]!=b'PK\x03\x04':raise ValueError('invalid train local header')
    h=struct.unpack('<4s5H3I2H',head);local_flags,local_method,nlen,xlen=h[2],h[3],h[-2],h[-1]
    if local_flags!=flags or local_method!=method or method not in (0,8):raise ValueError('train header mismatch')
    data_start=offset+30+nlen+xlen;end=data_start+comp
    if end>cdoff or any(offset<e[6]<end for e in entries if e[0]!=name):raise ValueError('overlapping entry')
    compressed=interval(url,data_start,end-1,size)
    data=zlib.decompress(compressed,-15) if method==8 else compressed
    if len(data)!=uncomp or zlib.crc32(data)&0xffffffff!=crc or hashlib.sha256(data).hexdigest()!=expected_sha:raise ValueError('train digest mismatch')
    return data,{'artifact_id':artifact,'archive_size':size,'archive_metadata_digest':meta.get('digest'),'member_sha256':hashlib.sha256(data).hexdigest(),'member':name,'requested_only':'EOCD, central directory, selected local fixed header and compressed member'}

def sha(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def normal(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def hashes(s):
    if not isinstance(s,str):raise ValueError('field type')
    return {'raw':sha(s),'normalized':sha(normal(s))}
def gh(path):
    for attempt in range(4):
        p=subprocess.run(['gh','api','-H','Accept: application/vnd.github.raw+json',path],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if p.returncode==0:return p.stdout
        if attempt==3:raise RuntimeError('public candidate unavailable')
        time.sleep(2**attempt)
def emit(name,obj):
    data=json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
    path=ROOT/'out'/('p58-'+name+'.json');path.parent.mkdir(exist_ok=True);path.write_bytes(data+b'\n')
    packed=base64.b64encode(gzip.compress(data,mtime=0)).decode()
    chunks=[packed[i:i+8000] for i in range(0,len(packed),8000)]
    for i,chunk in enumerate(chunks):print(f'::notice title=P58_{name.upper()}_{i+1:03d}_OF_{len(chunks):03d}::{chunk}',flush=True)
def main():
    assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.getenv('GITHUB_RUN_ATTEMPT')=='1'
    assert (ROOT/'docs/reports/p58-hash-export-intent.json').is_file()
    # All decisions and source identities pinned in committed intent. Progress
    # contains labels only; if any open succeeds and execution fails, no retry.
    # Verify both ZIP member names/central directories before the first payload.
    extract_one(15760945741,'val.jsonl','d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6',metadata_only=True)
    extract_one(15760491232,'held351_v4.jsonl','27be1f7e2ab2576764b57c5e8f74b733eec30145cc6ce39e61ffcd69658ea981',metadata_only=True)
    tree=subprocess.run(['git','ls-tree','HEAD','data/v6_ai250/blind-input.json'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if tree.returncode or b'af37131b68a3e285fc14eebcc3aa798e3e97210e' not in tree.stdout:raise ValueError('AI blob metadata unavailable')
    records={};journal=[]
    for label,aid,name,expected,count in [
      ('val',15760945741,'val.jsonl','d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6',150),
      ('held',15760491232,'held351_v4.jsonl','27be1f7e2ab2576764b57c5e8f74b733eec30145cc6ce39e61ffcd69658ea981',351)]:
        print('P58_PROTECTED_OPEN_INTENT_'+label.upper(),flush=True)
        raw,meta=extract_one(aid,name,expected);items=[json.loads(line) for line in raw.splitlines() if line.strip()]
        if len(items)!=count or len({x['pair_id'] for x in items})!=count:raise ValueError('pair count mismatch')
        records[label]=[{'id_sha256':sha(str(x['pair_id'])),'answer':hashes(x['model_output'])} for x in items]
        journal.append({'source':label,'pairs':count,'member_sha256':expected,'member':name,'artifact_id':aid,'access':'one-time hash export; contents not displayed'})
        del raw,items
        emit(label,{'count':count,'items':records[label]})
    print('P58_PROTECTED_OPEN_INTENT_AI250',flush=True)
    git_blob='af37131b68a3e285fc14eebcc3aa798e3e97210e'
    proc=subprocess.run(['git','show','HEAD:data/v6_ai250/blind-input.json'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
    if proc.returncode:raise RuntimeError('AI250 blob unavailable')
    blob=proc.stdout
    if hashlib.sha1(('blob '+str(len(blob))+'\0').encode()+blob).hexdigest()!=git_blob:raise ValueError('AI250 blob mismatch')
    body=json.loads(blob);items=body['items']
    if len(items)!=250 or len({x['annotation_id'] for x in items})!=250:raise ValueError('AI250 pair count mismatch')
    # Existing schema has question_text and model_output, not a separate claim
    # field. Hash both; no claim completeness beyond those fields is asserted.
    records['ai250']=[{'id_sha256':sha(str(x['annotation_id'])),'answer':hashes(x['model_output']),'question':hashes(x['question_text'])} for x in items]
    journal.append({'source':'ai250','pairs':250,'git_blob_sha1':git_blob,'fields':['model_output','question_text'],'access':'one-time hash export; contents not displayed'})
    del proc,blob,body,items
    emit('ai250',{'count':250,'items':records['ai250']})
    assert len(records['val'])==150 and len(records['held'])==351 and len(records['ai250'])==250
    # The exported file is strictly a list of hashes and counts; no source IDs.
    index={'schema':'p58-hash-index-v1','normalization':'NFC + casefold + whitespace collapse',
           'counts':{k:len(v) for k,v in records.items()},'items':records}
    # Complete export before reading candidate payloads for hash comparison.
    emit('index',index)
    result={}
    for label,data in [('val',records['val']),('held',records['held']),('ai250',records['ai250'])]:
        out=set();ids=set()
        for item in data:
            ids.add(item['id_sha256']);out.update(item['answer'].values())
            if label=='ai250':out.update(item['question'].values())
        result[label]={'values':out,'ids':ids}
    def tally(rows):
        out={'candidate_rows':len(rows)}
        for label,idx in result.items():
            for kind in ('claim','evidence'):
                out[label+'_'+kind+'_matched_rows']=(sum(bool({h for text in row[kind] for h in hashes(text).values()} & idx['values']) for row in rows) if any(row[kind] for row in rows) else None)
            out[label+'_id_matched_rows']=(sum(bool({sha(i) for i in row['ids']} & idx['ids']) for row in rows) if any(row['ids'] for row in rows) else None)
        return out
    b=gh('repos/Teplitsa/factbutcher-benchmark/contents/data/factbutcher_benchmark_v1.jsonl?ref=dataset-v1.0.0')
    if hashlib.sha256(b).hexdigest()!='517e46b55d60df9cb8081646e126e47c88e7969bdc3219f4d5a14627abb7377f':raise ValueError('candidate changed')
    rr=[json.loads(l) for l in b.splitlines() if l.strip()];assert len(rr)==423
    out={'FactButcher':tally([{'claim':[x['claim']],'evidence':[],'ids':[str(x['claim_id'])]} for x in rr])};del b,rr
    b=gh('repos/utahnlp/x-fact/contents/data/x-fact/zeroshot.tsv?ref=c58b1ea78753977528485469428ff356a4b837e4')
    if hashlib.sha256(b).hexdigest()!='232bd633052a8b75e6046aba8cdd594737c27ddfa539a117d1b9ff3f9c080841':raise ValueError('candidate changed')
    csvrows=csv.DictReader(io.StringIO(b.decode('utf8'),newline=''),delimiter='\t');rows=[]
    for x in csvrows:
        if x['language'].strip().casefold() in ('ru','russian') and x['claim']:rows.append({'claim':[x['claim']],'evidence':[x.get('evidence_'+str(i),'') for i in range(1,6) if x.get('evidence_'+str(i),'')],'ids':[]})
    assert len(rows)==434;out['X-FACT']=tally(rows)
    out['scope']='Exact and normalized candidate claims/evidence vs approved fields; 0/N does not prove no prior use, semantic independence, validity of evidence or complete historical TRAIN.'
    out['run_id']=int(os.environ['GITHUB_RUN_ID']);emit('overlap',out)
    emit('journal',{'schema':'p58-access-journal-v1','intent':'P58: однократный хеш-экспорт под санкцией куратора, содержимое не отображалось',
       'counts':index['counts'],'sources':journal,'run_id':out['run_id'],'head_sha':os.environ['GITHUB_SHA'],
       'notice':'Открытие только для хеш-экспорта (P58), содержимое не отображалось. Не использовать для оценки модели.'})
if __name__=='__main__':
    try:main()
    except Exception as e:
        print('P58_ABORT_'+type(e).__name__+'; DO NOT RETRY if any protected open intent was issued',flush=True)
        raise SystemExit(1)
