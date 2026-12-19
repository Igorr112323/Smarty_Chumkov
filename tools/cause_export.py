"""After evaluation, refit on the union of five out-of-sample calibration groups."""
from pathlib import Path
import json
from statistics import median
from tools.cause_dev import load_views,examples,fit

def main():
    cfg=json.loads(Path('tools/cause_lock.json').read_text('utf8'))
    rows=examples()
    groups={}
    for k in range(5):
        c=load_views(k,'c')
        assert set(groups).isdisjoint(c)
        groups.update(c)
    assert set(groups)==set(range(551))
    h=fit(groups,rows)
    gain=None
    if cfg['family']=='gain':
        from tools.cause_gain import train
        gain=train(rows,groups)
    dst=Path('tools/cause_release.json')
    dst.write_text(json.dumps(dict(schema='cause-1',config=cfg,cut=median(cfg['cuts']),heads=h,gain=gain),
                              allow_nan=False,separators=(',',':'))+'\n','utf8')
    print(h['diagnostics'],dst.stat().st_size,flush=True)
if __name__=='__main__':
    main()
