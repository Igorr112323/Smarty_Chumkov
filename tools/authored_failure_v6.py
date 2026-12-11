"""Publish diagnostics from authored-only JUnit, never rerun tests or a corpus."""
import argparse
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT))
from tools.protocol_common import provenance,write_json


def summarize(path, source_run=None):
    root=ET.parse(path).getroot()
    cases=list(root.iter('testcase')); failures=[]
    for case in cases:
        for tag in ('failure','error'):
            for error in case.findall(tag):
                failures.append({'test':case.get('classname','')+'::'+case.get('name',''),
                    'kind':tag,'message':error.get('message','')[:3000], 'trace':(error.text or '')[-12000:]})
    return {'schema':'v6-authored-JUnit-diagnostic-v1','provenance':provenance(), 'source_run':source_run,
        'tests':len(cases),'failures':failures,'skipped':sum(c.find('skipped') is not None for c in cases),
        'test_or_corpus_execution_performed_by_this_tool':False, 'all_pass':bool(cases) and not failures}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--junit',required=True);p.add_argument('--source-run',type=int)
    p.add_argument('--out',default='out/contract40-fixtures/v6-contract40-fixtures.json');args=p.parse_args(argv)
    write_json(args.out,summarize(args.junit,args.source_run))


if __name__=='__main__': main()
