"""Verify an immutable, local-only SHA256SUMS inventory. Never follows aliases."""
from pathlib import Path
import hashlib,sys,stat
if not __debug__:raise RuntimeError('Run with assertions')
D=Path(__file__).resolve().parent.parent
assert D==Path('F:/Smarty_Chumkov_work/work/w64/xgg')
MANIFEST=D/'SHA256SUMS'

def files(folder):
    for p in folder.iterdir():
        s=p.lstat()
        assert not p.is_symlink() and not (getattr(s,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT)
        assert p==p.resolve() and p.is_relative_to(D)
        if p.is_dir():
            yield from files(p)
        elif p!=MANIFEST:
            assert stat.S_ISREG(s.st_mode)
            yield p

def main():
    if sys.argv[1:] not in ([],['--create-once']):raise SystemExit('Use no arguments for verification.')
    assert (D/'complete.json').is_file() and (D/'HANDOFF.md').is_file()
    assert (D/'audit/verified.json').is_file() and (D/'audit/margins.csv').is_file()
    assert (D/'audit/review.json').is_file()
    inventory=sorted((p.relative_to(D).as_posix(),p) for p in files(D))
    assert len({name.casefold() for name,p in inventory})==len(inventory)
    assert all('\n' not in name and '\r' not in name for name,p in inventory)
    lines=[]
    size=0
    for name,p in inventory:
        payload=p.read_bytes()
        size+=len(payload)
        lines.append(hashlib.sha256(payload).hexdigest()+'  '+name+'\n')
    data=''.join(lines).encode('utf-8')
    if sys.argv[1:]==['--create-once']:
        with MANIFEST.open('xb') as dst:
            assert dst.write(data)==len(data)
    assert MANIFEST.read_bytes()==data,'Inventory changed'
    print('XGG SHA256SUMS matches',len(inventory),'files',size,'bytes excluding manifest',hashlib.sha256(data).hexdigest())
if __name__=='__main__':main()
