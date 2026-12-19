"""Read only the GoldP train partition. Do not infer unsupported spans from evidence."""
import gzip,json,hashlib,tempfile,subprocess,sys
from pathlib import Path
sys.path.insert(0,'out/columnlib')
import duckdb
URL='https://huggingface.co/datasets/google-research-datasets/tydiqa/resolve/da78f23f9119363459acbaf46bf89426ff26c259/secondary_task/train-00000-of-00001.parquet'
def run():
    with tempfile.TemporaryDirectory(dir='out') as root:
        p=Path(root)/'tydi.parquet'
        subprocess.run(['curl.exe','-fLsS','--retry','2','--max-time','90',URL,'-o',str(p)],check=True)
        assert hashlib.sha256(p.read_bytes()).hexdigest()=='8139944554bcd89f6c4b167b93c9a63ec44a6d97b8caebe049061f78fcc0e786'
        table=duckdb.read_parquet(str(p))
        print(table.columns,table.shape)
        v=table.filter("starts_with(id, 'russian')").project("id,context,question,answers").fetchall()
        print(len(v),str(v[0][-1])[:120])
        del table
        with gzip.open('out/ex20-tydi.jsonl.gz','wt',encoding='utf8') as g:
            for r in v:
                print(json.dumps(r,ensure_ascii=False),file=g)
if __name__=='__main__':
    run()
