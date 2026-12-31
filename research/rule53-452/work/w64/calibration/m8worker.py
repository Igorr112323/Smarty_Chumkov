"""Offline isolated CPython worker. No result includes source strings or pair IDs."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import sys
from time import perf_counter_ns
from contextlib import redirect_stdout, redirect_stderr


def guard(event, args):
    if event in ('socket.connect', 'socket.bind', 'socket.getaddrinfo', 'socket.gethostbyname',
                 'socket.sendto', 'subprocess.Popen', 'os.system'):
        raise RuntimeError('offline-only')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def journal(file, row):
    blob = (json.dumps(row, ensure_ascii=True, sort_keys=True, allow_nan=False) + '\n').encode('ascii')
    file.write(blob)
    file.flush()
    os.fsync(file.fileno())


def number(x):
    return x if type(x) in (int, float) and math.isfinite(x) else None


def output(r, answer, document):
    meta = r['meta']
    return dict(
        estimate=number(r.get('ai_share')), raw=number(meta.get('ai_share_raw')),
        accepted=meta.get('ai_share_validation_accepted') is True,
        calibrated=meta.get('ai_share_calibrated') is True,
        non_authorship=meta.get('ai_authorship_verified') is False,
        lexical=meta.get('ai_share_estimator') == 'lexical',
        schema=meta.get('ai_share_signal_schema') == 'sentence-copy-novelty-v1',
        unit=meta.get('ai_share_definition') == 'noncopy_sentence_fraction',
        backend=meta.get('backend') == 'compact',
        lengths=(meta.get('answer_len') == len(answer) and meta.get('doc_len') == len(document)),
    )


def main():
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise RuntimeError('isolated CPython required')
    sys.addaudithook(guard)
    run = Path.cwd()
    package = run/'app'
    if (run.parent != Path(__file__).resolve().parent or run.drive != 'F:' or
            run != run.resolve() or package != package.resolve()):
        raise ValueError('unsafe work directory')
    inputs = json.load(sys.stdin.buffer)
    with (run/'observations.jsonl').open('xb') as f:
        try:
            sys.path.insert(0, str(package))
            t0 = perf_counter_ns()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                import spanver
                from spanver import product
            provenance = dict(python=sys.version.split()[0], version=spanver.__version__, name=product.NAME,
                              since_import_ns=perf_counter_ns()-t0, module=sha(Path(product.__file__)),
                              model=product.MODEL_SHA, numeric=getattr(product,'NUMERIC_SHA', None),
                              calibration=product.CALIBRATION_SHA, size=product._MODEL.stat().st_size)
            if provenance['python'] != '3.10.11':
                raise ValueError('python')
            if Path(product.__file__).resolve() != package/'spanver/product.py':
                raise ValueError('module')
            for key, value in inputs['expected'].items():
                if provenance[key] != value:
                    raise ValueError('metadata mismatch')
            if product._MODEL.resolve().parent != package/'spanver' or sha(product._MODEL) != provenance['model']:
                raise ValueError('weights')
            if product._CFILE.resolve() != package/'spanver/share_calibration.json' or sha(product._CFILE) != provenance['calibration']:
                raise ValueError('curve')
            journal(f, dict(event='worker', proof=provenance))
            for index, (answer, document) in enumerate(inputs['pairs']):
                try:
                    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                        start = perf_counter_ns()
                        r = product.verify(answer, document, backend='compact')
                        stop = perf_counter_ns()
                    row = output(r, answer, document)
                    row.update(event='observation', index=index, verify_ns=stop-start)
                except Exception as e:
                    row = dict(event='error', index=index, kind=type(e).__name__)
                journal(f, row)
            if any(mod in sys.modules for mod in ('torch','transformers','sklearn','numpy')):
                raise RuntimeError('non-standard dependency')
            for name, mod in list(sys.modules.items()):
                if name == 'spanver' or name.startswith('spanver.'):
                    if package not in Path(mod.__file__).resolve().parents:
                        raise RuntimeError('non-local source')
            cfg = product.decode(product._MODEL.read_bytes())
            model = cfg['weights'] if provenance['version']=='0.4.0' else cfg['model']
            theta = cfg['theta'] if 'theta' in cfg else model['theta']
            if ('theta' in model and model['theta'] != theta) or cfg['name'] != product.NAME:
                raise ValueError('inconsistent model')
            def canonical(value):
                return hashlib.sha256((json.dumps(value, ensure_ascii=False, sort_keys=True,
                                      separators=(',', ':'), allow_nan=False)+'\n').encode('utf8')).hexdigest()
            journal(f, dict(event='end', n=len(inputs['pairs']), canonical_config=canonical(cfg),
                            canonical_model=canonical(model), canonical_theta=canonical(theta),
                            canonical_recipe=canonical(model.get('recipe',cfg.get('recipe')))))
        except Exception as e:
            journal(f, dict(event='fatal', kind=type(e).__name__))
            return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
