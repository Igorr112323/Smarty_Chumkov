"""Copy only the two pinned browser-test libraries from the already installed offline runtime."""
import sys,os,json,hashlib,stat
from pathlib import Path
def run():
    here=Path(__file__).resolve().parent
    assert here==Path('F:/Smarty_Chumkov_work/work/w64/clients')
    node=Path(os.environ['NODE63']).resolve(strict=True)
    pw=Path(os.environ['PW_DIR63']).resolve(strict=True)
    assert pw==node.parents[1]/'node_modules' and pw.drive.upper()=='C:'
    sha=lambda b:hashlib.sha256(b).hexdigest()
    assert sha(node.read_bytes())=='b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484'
    dest=here/'deps/node_modules'
    assert dest.resolve()==dest and dest.drive.upper()=='F:'
    assert not dest.exists()
    names=['playwright','playwright-core']
    for n,digest in zip(names,['ca170ec143a88ed3043ac953eb3b2377b2b97304104f4e1e23316684ce2c35af',
                              '07c47543631fef9508760365dee9fbe958c562093ec8d122543949ed231f233f']):
        raw=(pw/n/'package.json').read_bytes()
        assert sha(raw)==digest and json.loads(raw)['version']=='1.62.1'
    digests={}
    bytes_total=0
    for n in names:
        root=pw/n
        assert root.is_dir() and root.resolve()==root and not root.is_junction()
        for item in sorted(root.rglob('*')):
            assert not item.is_symlink() and not item.is_junction() and item.resolve()==item
            if item.is_dir():continue
            assert item.is_file()
            relative=item.relative_to(pw)
            path=dest/relative
            assert dest in path.parents and path.resolve()==path and not path.exists()
            raw=item.read_bytes()
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(raw)
            assert path.read_bytes()==raw
            digests[relative.as_posix()]=sha(raw)
            bytes_total+=len(raw)
    print(len(digests),bytes_total)
    with (here/'deps/copy.json').open('x',encoding='utf8') as f:json.dump(dict(protocol_version='1.0.0',
        source='local Node runtime, sibling node_modules',version='1.62.1',sizes=bytes_total,files=digests),f,indent=2,sort_keys=True)
if __name__=='__main__':run()
