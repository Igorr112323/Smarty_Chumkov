"""Record the next development profile of the same synthetic comparisons."""
from engine63 import *
from compat63 import catalog
from hot63 import profile
def main(phase):
    assert phase in ('E1','E2')
    for s in TRIALS:
        it=catalog(s)[0]
        scope=proof(it,phase)
        p,folder=location(it,phase)
        program=ROOTS/phase/it['name']/'hot.json'
        profile(scope,folder,program)
if __name__=='__main__':main(sys.argv[1])
