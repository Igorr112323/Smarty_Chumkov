"""Fit additional deployment trees on all TRAIN only. Never used to score T."""
import gzip
import json
from pathlib import Path
from tools.claim_bag import train
from tools.window_data import data,isolation

def main():
    rows = data()
    keys = isolation(rows)
    val = set().union(*keys[551:701])
    ix = [i for i,k in enumerate(keys) if not val.intersection(k)]
    assert len(ix)==2584
    d1 = json.loads(Path('spanver/ranker_weights.json').read_text('utf8'))
    states = train(rows,ix,{},d1)
    binary = json.dumps(states,separators=(',',':'),allow_nan=False).encode()
    dest = Path('out/claim-models.json.gz')
    dest.write_bytes(gzip.compress(binary,compresslevel=9,mtime=0))
    print(dest.stat().st_size)

if __name__=='__main__':
    main()
