"""Bounded candidate claim/ID vs committed document fingerprints; no row output.

Not a complete overlap check: fingerprint covers held+VAL document hashes and
IDs only, not response text, TRAIN, AI250, semantic similarity or exposure.
The protected payloads are never opened. Uses public candidate content only in
memory and emits only aggregate numbers and SHA, with no examples or labels.
"""
import hashlib, json, subprocess, unicodedata

def main():
    raw=subprocess.check_output(['gh','api','-H','Accept: application/vnd.github.raw+json',
      'repos/Teplitsa/factbutcher-benchmark/contents/data/factbutcher_benchmark_v1.jsonl?ref=dataset-v1.0.0'])
    data=[json.loads(line) for line in raw.splitlines() if line.strip()]
    assert len(data)==423
    metadata=json.loads(subprocess.check_output(['git','show','HEAD:data/protected_fingerprints.json']))
    assert metadata['version']=='data-v4.1.0'
    out={'scope':'FactButcher claims vs previously committed held/validation document fingerprints and pair IDs only',
         'candidate_rows':len(data),'candidate_sha256':hashlib.sha256(raw).hexdigest(),
         'limitations':'Not answer-text, TRAIN or AI250 overlap; ID namespaces differ; not evidence of no historical access or independent evaluation.', 'by_role':{}}
    for name,role in metadata['roles'].items():
        keys=set(role['document_keys']);ids=set(role['pair_ids']);hits_text=hits_id=0
        for row in data:
            text=row.get('claim');ident=row.get('claim_id');assert isinstance(text,str) and text and isinstance(ident,str) and ident
            norm=' '.join(unicodedata.normalize('NFC',text).casefold().split())
            digest=lambda x:hashlib.sha256(x.encode('utf-8')).hexdigest()
            hits_text+=bool({'raw:'+digest(text),'norm:'+digest(norm)} & keys);hits_id+=ident in ids
        out['by_role'][name]={'claim_equals_document_count':hits_text,'claim_id_equals_pair_id_count':hits_id,'candidate_rows':len(data)}
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
