"""Retrieve pinned public train partitions, and retain only Russian columns locally."""
from pathlib import Path
import gzip,hashlib,json,sys,subprocess,tempfile,shutil
sys.path.insert(0,'out/columnlib')
import duckdb
base=Path('out')
rev='4eeefd34887702f6c07e7ef0348ce2eddc90dd6b'
root='https://huggingface.co/datasets/CMCenjoyer/ragbench-ru/resolve/'+rev+'/'
parts=('hotpotqa','hagrid','delucionqa','expertqa','covidqa','cuad','finqa')
cols='id,question_ru,response_ru,documents_sentences_ru,response_sentences,unsupported_response_sentence_keys,adherence_score,annotating_model_name'
def run():
    duckdb.execute("SET threads=1")
    spec={r['path']:r for r in json.loads(Path('tools/prec_rbr.json').read_text('utf8'))}
    for tag in parts:
        dest=base/('ex20-'+tag+'.jsonl.gz')
        if dest.exists():
            continue
        filename=tag+'/train-00000-of-00001.parquet'
        meta=spec[filename]
        with tempfile.TemporaryDirectory(dir=base) as tmp:
            f=base/'hotpotqa.parquet' if tag=='hotpotqa' and (base/'hotpotqa.parquet').exists() else Path(tmp)/'subset.parquet'
            if not f.exists():
                if shutil.disk_usage(base).free<meta['size']+50000000:
                    print('insufficient disk',tag)
                    continue
                subprocess.run(['curl.exe','-fLsS','--retry','2','--max-time','150',root+filename,'-o',str(f)],check=True)
            with f.open('rb') as stream:
                sha=hashlib.file_digest(stream,'sha256').hexdigest()
            assert sha==meta['lfs']['oid'] and f.stat().st_size==meta['size']
            rel=duckdb.read_parquet(str(f)).project(cols)
            path=Path(tmp)/'data.gz'
            count=0
            with gzip.open(path,'wt',encoding='utf8') as g:
                while chunk:=rel.fetchmany(60):
                    for row in chunk:
                        count+=1
                        print(json.dumps(row,ensure_ascii=False,separators=(',',':')),file=g)
            del rel
            path.replace(dest)
            print(tag,count,sha,dest.stat().st_size,flush=True)
if __name__=='__main__':
    run()
