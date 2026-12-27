"""Explicit synthetic-only unit suite, with the repository corpus guard and Windows argv checking."""
from pathlib import Path
import os,sys,subprocess,json,hashlib,time,datetime,ast,tempfile
ROOT=Path(os.environ['ROOT_PROJECT']).resolve()
W=Path(os.environ['WORK63']).resolve()
EXTRA=W/'audit/synthetic'
GUARD=ROOT/'tests/isolation'
HERE=Path(__file__).resolve().parent
PINS={"windows_test_support":"0cac336cd86e5b99405542ed3500a4aeddd79084","detector_augmentation":"786d83543a61232e2ff5490991543d7b72087206","span_coordinates":"99612d24012fc09aa4d9eb334005b16839740d7e","tune_type_thresholds":"c0d8fc68a0dffbbb095736842f67a3bc9c814106","make_candidates":"704d7ce7aa4cf91a939a677914691ce5e8d58776","sweep_detector":"e3d428c9095442fbe16a9c3981dce86488bd893c","synth_rushallu_v26":"c259d6ce3574a5c103b06a7e15bf33a77e37e17d","v11_lab":"1f8a6e8b9fecaa25fe861bda59f9bcc5f7caf185"}
RULES='39 42 42b 43b 44 45 46 47 48 49 50 52 53 54 57 58'.split()
BASIC='api product34 package contract_share evaluate assertions span_coordinates logic_support token_ranges types entity_support normalize_exact module decode detector_boundaries span_confidence split snap'.split()
RUNTIME='model_head_binding model_features model_score model_token_semantics fresh_ranker calibration'.split()
PROTOCOL=['inclusive_iou_at_boundary','match_maximum_iou_not_first_eligible_gold',
   'match_is_one_to_one_and_ties_follow_gold_order','fixed_tokenizer_and_endpoint_coverage',
   'exact_confusion_counts_and_pair_existence','candidate_fpr_has_explicit_finite_universe',
   'micro_aggregation_not_mean_of_pair_metrics','zero_denominator_is_explicit_and_no_rounding_before_gate',
   'fragment_universe_is_frozen_independently_of_detector']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def testpaths(suite):
    if suite=='runtime':return ['tests/test_'+n+'.py' for n in RUNTIME]
    if suite=='children':return ['tests/test_cli.py','tests/test_ranker.py']
    if suite!='regression':raise SystemExit('Use regression, children or runtime')
    file=EXTRA/'tests/test_candidates.py'
    src=ROOT/'tests/test_candidates.py'
    if not file.exists():
        file.parent.mkdir(exist_ok=True)
        with file.open('xb') as fh:fh.write(src.read_bytes())
    assert sha(file)==sha(src)
    return (['tests/test_rule'+n+'.py' for n in RULES]+['tests/test_'+n+'.py' for n in BASIC]+
         ['tests/test_protocol.py::test_'+n for n in PROTOCOL]+[str(file)])
def support():
    for key,oid in PINS.items():
        path=EXTRA/'tools'/(key+'.py')
        if not path.exists():path=ROOT/'tools'/(key+'.py')
        data=path.read_bytes()
        assert hashlib.sha1(('blob %s\0'%len(data)).encode()+data).hexdigest()==oid
    assert sha(GUARD/'unit_data_guard.py')=='228a33f9488ca44f6e6eea50dfa364eeb9a0c73a604afa5b315455cb21e39c93'
def extra_guard(event,args):
    if event in ('socket.getaddrinfo','socket.gethostbyname'):
        if args[0] not in ('127.0.0.1','localhost','::1',None):raise PermissionError('loopback only')
    if event in ('socket.connect','socket.bind','socket.sendto'):
        if args[1][0] not in ('127.0.0.1','::1'):raise PermissionError('loopback only')
    if event=='open':
        p=args[0]
        if isinstance(p,(str,bytes,os.PathLike)):
            name=os.fsdecode(p).replace('\\','/').lower()
            if name.endswith('semantic_acceptance.json') or '/.git/objects/' in name:
                raise PermissionError('outside unit scope')
def main():
    suite=sys.argv[1]
    assert len(sys.argv)==2 and __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    os.chdir(ROOT)
    support()
    executable=sys.version.split()[0]
    if suite=='runtime':
        assert executable=='3.12.14'
        library=Path(os.environ['LIB62'])/'pythonlibLocal'
        layers=Path(os.environ['BDEPS63'])/'runtime'
        sys.path[:0]=[str(library),str(layers)]
    else:assert executable=='3.10.11'
    os.environ.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD='1',PYTHONPATH=str(GUARD)+os.pathsep+str(ROOT),
       PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONUTF8='1',PYTHONIOENCODING='utf-8')
    sys.path[:0]=[str(GUARD),str(ROOT),str(EXTRA),str(ROOT/'tools/wave62')]
    import regress62 as base,unit_data_guard as guard
    assert base.ROOT==guard.ROOT==ROOT
    sys.addaudithook(base.audit)
    sys.addaudithook(extra_guard)
    for key in ('Dataset/x','artifacts/y','out/check.jsonl'):
        try:base.audit('open',(ROOT/key,'r',0))
        except PermissionError:pass
        else:raise AssertionError('guard inactive')
    supplied=testpaths(suite)
    labels={}
    for t in supplied:
        path=Path(t.split('::',1)[0]).resolve()
        assert path.is_file() and (ROOT in path.parents or EXTRA in path.parents)
        labels[path.name]=sha(path)
    folder=W/'unit'/suite
    folder.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(dir=folder,prefix='attempt-'))
    import pytest
    args=['-q','-ra','--tb=short','-p','no:cacheprovider','--basetemp',str(out/'tmp'),
          '--junitxml',str(out/'tests.xml'),*supplied]
    info=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),launcher=sha(Path(__file__)),python=executable,
       pytest=pytest.__version__,guard=sha(GUARD/'unit_data_guard.py'),adapter=sha(ROOT/'tools/wave62/regress62.py'),
       suite=suite,extra=PINS,selected=supplied,tests=labels,python_exe=sha(Path(sys.executable)))
    print('start',out.name,info['pytest'],now:=info['utc'],flush=True)
    code=pytest.main(args)
    import xml.etree.ElementTree as ET
    x=ET.parse(out/'tests.xml').getroot().find('testsuite')
    summary={k:int(x.attrib[k]) for k in ('tests','errors','skipped','failures')}
    summary['passed']=summary['tests']-sum(summary[k] for k in ('errors','skipped','failures'))
    info.update(exit=int(code),summary=summary,seconds=x.attrib['time'],xml=sha(out/'tests.xml'))
    with (out/'receipt.json').open('x',encoding='utf8') as f:json.dump(info,f,ensure_ascii=False,indent=1)
    print('receipt',out.name,summary,flush=True)
    return int(code)
if __name__=='__main__':raise SystemExit(main())
