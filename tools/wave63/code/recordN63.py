"""Finish verification of an already fitted neural family. This module never launches training."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import refit63 as rr
def record():
    dest=rr.directory('replay63-01')
    rr.guard(dest)
    source=rr.BASE/'logs-replayLate63.txt'
    log=dest/'logs/N-1798340544631142200.txt'
    assert rr.sha(log)=='a8ea420c85e116ae2fcacb70fac68f3042fbdc550e582f05dbeed71cca167f82'
    started='2026-12-27T03:02:24.646765+00:00'
    assert 'REPEAT N '+started in source.read_text(encoding='utf-8-sig')
    assert 'N complete ' in log.read_text(encoding='utf8').splitlines()[-1]
    original=rr.sha(rr.CODE/'replicate63.py')
    assert original=='698840bc6b25cbec70cca390b8b48c42a54b92b87762178294827bfb2d9a4965'
    evidence=rr.compare(dest,'N')
    step=dict(name='N',utc=rr.now(),started=started,driver=original,module=rr.sha(rr.CODE/'fitN63.py'),
              args=[],evidence=[evidence],log=rr.sha(log),logfile=log.name,
              continuation=dict(previous_compare='stopped while comparing a timestamped A/training.json link in source',
               recorded=rr.sha(Path(__file__)),initial_log=rr.sha(source),recheck=rr.sha(rr.CODE/'refit63.py'),
               parents=[rr.sha(x/'A/training.json') for x in (rr.BASE,dest)],
               canonical_A=evidence['hashes']['source_A'],only_parent_difference='utc',fit_repeated_for_fix=False))
    rr.commit_receipt(dest/'steps/N.json',step)
    print('Recorded unchanged N from the first reproduction',rr.sha(dest/'steps/N.json'),flush=True)
if __name__=='__main__':record()
