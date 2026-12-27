"""Rebuild semantic and calibration tables from public totals or grouped histograms."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect63 import *
from functionalproof63 import *
def main():
    source=w/'function'
    scans={'production':read(source/'calibration.json'),'diagnostic':read(w/'calibration/diagnostic.json')}
    grouped=histogram(scans)
    jot(ev/'function/histogram.json',grouped)
    for name,d in [('calibration.csv',calibration(ev,code)),('semantic.csv',semantic(ev,code))]:
        put(k/'tables'/name,csvbytes(d))
        print(name,len(d))
    if sys.argv[1:]==['all']:
        publish(['function/own/'+n+'.json' for n in ('controls','start','index')])
        info=read(source/'own/index.json')
        publish(['function/own/releases/'+n+'.json' for n in info['releases']])
        d=probes(ev,code)
        put(k/'tables/probes.csv',csvbytes(d))
        print('Synthetic probes',len(d))
        copy(code/'functionalproof63.py',k/'tools/functionalproof63.py')
if __name__=='__main__':
    if not __debug__:raise SystemExit('need asserts')
    main()
