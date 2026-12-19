"""Use the fixed coordinate audit shared with the preceding series."""
from tools.veto28_measure import run,OUT,read,dump,store,cache,fingerprint,FIELDS,argparse
from tools.probe32_select import material,LOCK,score_hash
def main():
    if not __debug__:raise RuntimeError('Assertions required')
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['score','replay','final'])
    args=parser.parse_args()
    lock=read(LOCK)
    assert score_hash()==lock["score_hash"]
    assert all(fingerprint(k)==v for k,v in lock['inputs'].items())
    results=OUT/'32-scores.json'
    if args.mode=='score' and results.exists():raise FileExistsError('Use replay')
    winner=lock['chosen']
    if args.mode=='final':
        old=read(results)
        if not all(old['results'][t][winner]['qualified'] for t in ['t','c']):raise ValueError('No release')
        if (OUT/'32-final.json').exists():raise FileExistsError('Already finalized')
    ab,xy=run(lock,winner if args.mode=='final' else None,source=material)
    stats=dict(lock=fingerprint(LOCK),fields=FIELDS,chosen=winner,results=ab)
    if args.mode=='score':
        store('32-coords',xy)
        dump(OUT/'32-matrix.json',dict(chosen=winner,t=ab['t'][winner],c=ab['c'][winner]))
        dump(OUT/'32-chosen-coords.json',{t:xy[t][winner] for t in xy})
        dump(results,stats)
    else:
        orig=read(results);coords=cache('32-coords')
        assert orig['lock']==stats['lock'] and orig['chosen']==winner
        for t in ab:
            for n,v in ab[t].items():
                assert v==orig['results'][t][n] and xy[t][n]==coords[t][n]
        print('All coordinates and count cells identical',flush=True)
        if args.mode=='final':dump(OUT/'32-final.json',stats)
if __name__=='__main__':main()
