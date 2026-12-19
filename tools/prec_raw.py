"""Download the remaining pinned training sources only on explicit request."""
from pathlib import Path
import argparse,hashlib,json,subprocess,tempfile
ROOT=Path('out')
def urls():
    t='https://raw.githubusercontent.com/ParticleMedia/RAGTruth/c103204b9ce28d6bbad859304bf30de72b8ed8fe/dataset/'
    a='https://huggingface.co/datasets/opencompass/anah/resolve/12238ed44444a5ab4df100a1ef2b395cf49b624e/'
    n='https://huggingface.co/cointegrated/rubert-tiny-bilingual-nli/resolve/3907306f5e5d65e281a524c536883b766c89ded2/'
    r='https://huggingface.co/datasets/akozlova/RuFacts/resolve/e7479e7a64b58c410a6da6e350d34066fef3e493/raw/train.json'
    return {'ext-resp.jsonl':t+'response.jsonl','ext-source.jsonl':t+'source_info.jsonl',
        'ruf-train.json':r,
        **{f'anah-{tag}.jsonl':a+tag+'.jsonl' for tag in ('event','location','person','thing')},
        **{'nli20/'+f:n+f for f in ('tokenizer_config.json','tokenizer.json','special_tokens_map.json',
            'model.safetensors','config.json','README.md','vocab.txt')}}
def check(f,expected):
    with f.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=expected:
            raise ValueError(str(f))
def main():
    args=argparse.ArgumentParser()
    args.add_argument('--download',action='store_true')
    has=args.parse_args().download
    sums=json.loads(Path('tools/prec_digests.json').read_text('utf8'))
    assert set(sums)==set(urls())
    for file,url in urls().items():
        out=ROOT/file
        if not out.exists() and has:
            out.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
                p=Path(tmp)/'part'
                subprocess.run(['curl.exe','-fsSL','--retry','2','--max-time','300',url,'-o',str(p)],check=True)
                check(p,sums[file])
                p.rename(out)
        check(out,sums[file])
    print('verified',len(sums))
if __name__=='__main__':
    main()
