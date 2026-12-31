"""Attest the completed grid replays. Only the audit receipts and their SHA lists."""
from replay import *
PINS={
    'set04':'68ec49cc96fa1dc2af2177a35c8e07a39c9591a483d7527ce1cba1f358fb25a9',
    'set36':'24f1a932d199e808a2b1695c4d325af6122ede175a75498979d126fd4c39a2c9',
    'set01':'14d0ccb05686692a8e1076f2fee1164ea1b110c2172e7a55fe6c36cdac61b190'}
def main():
    assert __debug__ and sys.argv[1:] in (['create'],['check'])
    groups={};pins={};stats={};counts={};seen=set()
    def add(k,v):
        assert pins.setdefault(k,v)==v
    for tag,sha in PINS.items():
        d=P/tag
        assert h(d/'complete.json')==sha
        case=read(d/'complete.json')
        assert case['start']==h(d/'start.json') and not case['differences']
        assert case['train_grid_only'] and not case['observations_read']
        start=read(d/'start.json')
        for k,v in start['pins'].items():add(k,v)
        for key in ['start.json','complete.json']:add('review/exact/'+tag+'/'+key,h(d/key))
        assert sorted(start['groups'])==sorted(case['answers'])
        parts={}
        for gr,stamp in case['answers'].items():
            fp=d/(gr+'.json')
            assert h(fp)==stamp and gr not in groups
            add(fp.relative_to(W).as_posix(),stamp)
            result=read(fp)
            assert result['group']==gr and result['start']==case['start'] and not result['discrepancies']
            choices=list(result['both'].values())+[item for fold in result['fold'].values() for pair in fold for item in pair.values()]
            assert len(choices)==result['examined']==24 and sum(t['ties']>1 for t in choices)==result['exact_ties']
            for t in choices:
                assert 0<=t['ties']<=t['seen']<=result['eligible']
                assert (t['index'] is None)==(t['ties']==0)==(t['seen']==0)
            groups[gr]=dict(methods=case['summary'][gr],source=tag,sha256=stamp,chosen={k:t['index'] for k,t in result['both'].items()})
            for k,v in case['summary'][gr].items():
                parts[k]=parts.get(k,0)+v
                counts[k]=counts.get(k,0)+v
        assert parts==case['totals'];stats[tag]=parts
    assert sorted(groups)==sorted('xa xb xc xd xe xf xg xh xi xj xk xl xm xn xs xo xp xq xr xtb xu xv xw xx xy xz xga xgb xgc xgd xge xgf xgg xgh xgi xgj xgk xgl xgm xgn xgo'.split())
    assert counts==dict(alternatives=219436,eligible=208920,examined=984,discrepancies=0,exact_ties=434,
                        cell_vectors=2220760,checked_sums=994,definitions=1162)
    for k,t in pins.items():
        assert '..' not in k and not Path(k).is_absolute() and h(W/k)==t,k
    doc=dict(pins=pins,source=h(Path(__file__)),totals=counts,by_group=groups,per_replay=stats,
             observations_read=False,measures_performance=False,selection_reproduced=True)
    report=P/'summary41.json'
    if sys.argv[1]=='create':save(report,doc)
    assert read(report)==doc
    print('Checked',len(groups),len(pins),counts,h(report))
if __name__=='__main__':main()
