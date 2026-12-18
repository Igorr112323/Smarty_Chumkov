"""Bounded aggregate-only candidate overlap, with TRAIN-only gold and index.

No VAL/HELD/AI250 payload or mixed cache is opened. Only public candidates,
TRAIN-only artifact 15981936605, and preexisting protected fingerprints are
read. Fingerprints include document keys/IDs, not answers. AI250 unavailable.
"""
import base64, csv, hashlib, io, json, os, subprocess, time, unicodedata
from pathlib import Path
from tools import v7_ac_collect as v
from tools import v7_ac_evidence_reader as r

ROOT=Path(__file__).resolve().parent.parent

def h(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def norm(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())
def keys(s):return {'raw:'+h(s),'norm:'+h(norm(s))} if s else set()
def gh(path):
    for attempt in range(4):
        p=subprocess.run(['gh','api','-H','Accept: application/vnd.github.raw+json',path],stdout=subprocess.PIPE,stderr=subprocess.PIPE,check=False)
        if p.returncode==0:return p.stdout
        if attempt==3:raise RuntimeError('public transport failed')
        time.sleep(2**attempt)

def main():
    assert os.getenv('GITHUB_ACTIONS')=='true' and os.getenv('GITHUB_EVENT_NAME')=='workflow_dispatch'
    # This artifact is explicitly TRAIN-only and source-pinned; only one
    # permitted member is decompressed, no predicted values or labels used.
    binding=r.Binding(47636261727,'9f9bf647c0a74290b06246b9034d86f071cab37d',15981936605,'v6-QC-original-canonical-TRAIN-plaintext',4175718,'0185a4f21734680204df2f8773677ca3788fe06a85970c6ea92015883835e640')
    for attempt in range(4):
        try:goldraw=v.p4_member(binding,'registry/gold-qc.json');break
        except r.AccessBlocked:
            if attempt==3:raise
            time.sleep(2**attempt)
    assert r.sha(goldraw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9'
    body=r.strict_json(goldraw);rows=body['items'];doc=set();answer=set();ids=set()
    for x in rows:
        ids.add(str(x['pair_id']));doc.update(keys(x.get('document_text','')));answer.update(keys(x.get('model_output','')))
    size=len(rows);del goldraw,body,rows
    fp=json.loads((ROOT/'data/protected_fingerprints.json').read_text());assert fp['version']=='data-v4.1.0'
    def evaluate(data):
        result={'candidate_rows':len(data)}
        for label,index in [('train_gold_documents',doc),('train_gold_answers',answer)]:
            for field in ('claim','evidence'):
                result[label+'__'+field]=(sum(bool(set().union(*(keys(t) for t in x[field]))&index) for x in data) if any(x[field] for x in data) else None)
        result['train_gold_pair_id_matches']=(sum(bool(set(x['ids']) & ids) for x in data) if any(x['ids'] for x in data) else None)
        for role in ('historical_held','validation'):
            k=set(fp['roles'][role]['document_keys']);i=set(fp['roles'][role]['pair_ids'])
            for field in ('claim','evidence'):
                result[role+'_documents__'+field]=(sum(bool(set().union(*(keys(t) for t in x[field]))&k) for x in data) if any(x[field] for x in data) else None)
            result[role+'_pair_id_matches']=(sum(bool(set(x['ids']) & i) for x in data) if any(x['ids'] for x in data) else None)
            result[role+'_answer_text']='unavailable_in_index'
        result['ai250']='not_accessed_metadata_only';return result
    fact=gh('repos/Teplitsa/factbutcher-benchmark/contents/data/factbutcher_benchmark_v1.jsonl?ref=dataset-v1.0.0')
    rawrows=[json.loads(x) for x in fact.splitlines() if x.strip()];assert len(rawrows)==423
    fb=[{'claim':[row['claim']],'evidence':[],'ids':[str(row['claim_id'])]} for row in rawrows]
    result={'FactButcher':evaluate(fb)};result['FactButcher']['candidate_file_sha256']=hashlib.sha256(fact).hexdigest()
    del fact,rawrows,fb
    # Fix the remote public repository revision before fetching the five files.
    meta=r.strict_json(gh('repos/utahnlp/x-fact/commits/main'));revision=meta['sha'];assert len(revision)==40
    xr=[];files=[]
    for filename in ('train.all.tsv','dev.all.tsv','test.all.tsv','ood.tsv','zeroshot.tsv'):
        raw=gh('repos/utahnlp/x-fact/contents/data/x-fact/'+filename+'?ref='+revision)
        reader=csv.DictReader(io.StringIO(raw.decode('utf8'),newline=''),delimiter='\t');assert {'language','claim','evidence_1','evidence_2','evidence_3','evidence_4','evidence_5'}<=set(reader.fieldnames)
        selected=0
        for row in reader:
            if row['language'].casefold().strip() not in ('ru','russian'):continue
            claim=row['claim'];evidence=[row.get('evidence_'+str(n),'') for n in range(1,6)];evidence=[x for x in evidence if x]
            if claim:xr.append({'claim':[claim],'evidence':evidence,'ids':[]});selected+=1
        files.append({'file':filename,'sha256':hashlib.sha256(raw).hexdigest(),'ru_rows_with_claim':selected});del raw
    result['X-FACT']=evaluate(xr);result['X-FACT'].update({'files':files,'repo_commit':revision,'candidate_has_stable_pair_id':False})
    result['scope']='Exact raw or Unicode NFC/casefold/whitespace normalized equality only; no predictions, no text/labels/IDs in output.'
    result['train_scope']={'artifact_id':15981936605,'member':'registry/gold-qc.json','member_sha256':'346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9','rows_in_train_gold_member':size,'not_all_project_train':True}
    result['limits']='Only 551-source TRAIN QC gold (actual member count recorded), not all TRAIN; no VAL/HELD answers, AI250 or full history; comparisons do not establish no use; X-FACT candidate IDs absent; evidence semantics and rights not validated.'
    result['run_id']=int(os.environ['GITHUB_RUN_ID']);result['head_sha']=os.environ['GITHUB_SHA'];out=json.dumps(result,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    path=ROOT/'out/p56-overlap.json';path.parent.mkdir(exist_ok=True);path.write_text(out+'\n')
    print('::notice title=P56_OVERLAP_BASE64::'+base64.b64encode(out.encode()).decode(),flush=True)
if __name__=='__main__':main()
