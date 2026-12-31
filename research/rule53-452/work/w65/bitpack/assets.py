"""Optional build helper for a1. Do not package this helper itself."""
from hashlib import sha256
from pathlib import Path
import json

BASE = Path(__file__).resolve().parent
COMPLETE = '3d1ccd2eac5264558aeb2b24c6692800a1044926fa289db4644e347ab39d0857'


def _checked(path, sha):
    data = path.read_bytes()
    if sha256(data).hexdigest() != sha:
        raise ValueError('bitpack input mismatch')
    return data


def material(label: str) -> dict[str, bytes]:
    """One resource pair and the common decoder. Keys relative to spanver/."""
    root = BASE / 'a1'
    info = json.loads(_checked(root / 'complete.json', COMPLETE))
    if label not in info['files'] or not info['fits'] or info['selected'] != 'C':
        raise ValueError('unknown selection')
    folder = root / label
    rec = json.loads(_checked(folder / 'receipt.json', info['files'][label]))
    if rec['fold'] != label or rec['mode'] != 'C':
        raise ValueError('label mismatch')
    assets = {'decoder.py': _checked(BASE / 'decoder.py', info['decoder']['sha256'])}
    total = 0
    for key in ('style', 'answer'):
        name = key + '65.zlib'
        data = _checked(folder / name, rec[key]['sha256'])
        if len(data) != rec[key]['bytes']:
            raise ValueError('resource length')
        assets[name] = data
        total += len(data)
    if total != rec['total'] or total > 178000:
        raise ValueError('combined resource length')
    return assets


if __name__ == '__main__':
    for label in ('full','gkf0','gkf1','gkf2','gkf3','gkf4','v70','v71','v72','v73','v74'):
        material(label)
    for invalid in ('', 'other', '../full'):
        try:
            material(invalid)
        except ValueError:
            continue
        raise RuntimeError('unexpected label')
    print('verified 11 asset sets, rejected 3 invalid labels')
