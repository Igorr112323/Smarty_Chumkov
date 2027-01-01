"""Empirical source-mixture calibration, NOT a true AI-authorship estimator.

Separate lexical/model curves are fitted by CI on synthetic train mixtures,
validated on source-disjoint val mixtures. No five hard-coded points and no
mean head risk. A missing curve is an explicitly uncalibrated bounded signal.
"""
from pathlib import Path
FILE = Path(__file__).with_name('share_calibration.json')
def fit(observations):
    from .lean_fit65 import fit as _impl65
    return _impl65(observations)
def predict(raw, backend='lexical', payload=None):
    value = max(0., min(1., raw))
    if payload is None:
        if not FILE.is_file():
            return round(value,4)
        payload = _payload65()['curves'][backend]
    return round(max(0., min(1., payload['intercept']+payload['slope']*value)),4)
def model_signal(lexical_raw, token_rows):
    from .lean_fit65 import model_signal as _impl65
    return _impl65(lexical_raw,token_rows)
def copy_novelty(answer, document):
    """Fraction of sentence units not copied from document units (NOT AI origin).

    Unit-count weighting matches the declared synthetic source-count target;
    unlike a support deficit it does not call supported paraphrases copies.
    Unicode/case/whitespace normalization does not rewrite facts or offsets.
    """
    import re
    import unicodedata
    def units(text):
        return [re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', m.group()).casefold()).strip()
                for m in re.finditer(r'[^.!?\n]+[.!?]?', text or '') if m.group().strip()]
    source = set(units(document))
    response = units(answer)
    return sum(unit not in source for unit in response) / len(response) if response else 0.
def validation_accepted(backend='lexical'):
    # Older CI configs deliberately omit acceptance; missing proof is false.
    if not FILE.is_file():
        return False
    payload = _payload65()
    if 'accepted_backends' in payload:
        return payload['accepted_backends'].get(backend) is True
    return backend == 'lexical' and payload.get('validation_accepted') is True
def estimate(answer, document):
    """The shipped contract estimator is lexical in BOTH product backends.

    The model-specific signal is deliberately not exposed as contract ai_share.
    Curve availability is distinct from CI validation acceptance and authorship.
    Empty/whitespace-only input remains zero regardless of fitted intercept.
    """
    raw = copy_novelty(answer, document)
    payload = _payload65() if FILE.is_file() else {}
    calibrated = payload.get('signal_schema') == 'sentence-copy-novelty-v1' and 'lexical' in payload.get('curves', {})
    value = predict(raw, payload=payload['curves']['lexical']) if calibrated else round(raw, 4)
    if not (answer or '').strip():
        value = 0.
    accepted = calibrated and payload.get('accepted_backends', {}).get('lexical') is True
    return value, {'ai_share_raw': raw, 'ai_share_calibrated': calibrated,
                   'ai_share_validation_accepted': accepted, 'ai_share_estimator': 'lexical',
                   'ai_share_signal_schema': 'sentence-copy-novelty-v1',
                   'ai_share_scope': 'Calibrated synthetic sentence-source mixture; NOT proof of AI authorship' if accepted else 'UNCALIBRATED synthetic sentence-copy novelty; NOT proof of AI authorship',
                   'model_ai_share_status': 'experimental_not_shipped'}
__all__ = ('json', 'Path', 'FILE', 'fit', 'predict', 'model_signal', 'copy_novelty', 'validation_accepted', 'estimate')
def __dir__():
    return sorted(set(globals()) | {'json'})
def __getattr__(name):
    if name=='json':
        import json
        return json
    raise AttributeError(name)
def _payload65():
    raw = FILE.read_bytes()
    if raw == b'{\n  "schema": "source-mixture-share-v2",\n  "signal_schema": "sentence-copy-novelty-v1",\n  "contract_backend": "lexical",\n  "contract_applies_to": [\n    "lexical",\n    "ensemble"\n  ],\n  "scope": "Calibrated synthetic sentence-source mixture estimator; NOT proof of AI authorship",\n  "ai_origin_ground_truth": false,\n  "fit_split": "train",\n  "evaluation_split": "val",\n  "curves": {\n    "lexical": {\n      "method": "bounded-affine-least-squares-v1",\n      "slope": 1.0,\n      "intercept": 0.0,\n      "observations": 60\n    }\n  },\n  "validation_accepted": true,\n  "accepted_backends": {\n    "lexical": true,\n    "model": false\n  },\n  "model_share_status": "experimental_not_shipped",\n  "data_version": "data-v4.1.0",\n  "approved_data_manifest_sha256": "902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb",\n  "data_freeze_run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47175887634",\n  "training_data_sha256": {\n    "train.jsonl": "9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a",\n    "val.jsonl": "d2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6"\n  },\n  "registry_manifest_sha256": "5df3defdd81eef6e76c1e1e64cf1190fb62eaad32f23f6c4f1441aa52431e5b3",\n  "training_split": "train",\n  "selection_split": "val",\n  "protected_data_used_for_selection": false,\n  "source_mixtures_sha256": "3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4",\n  "training_source": {\n    "created_utc": "2026-12-04T02:09:03.245764+00:00",\n    "run_url": "https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47249260028",\n    "run_id": "47249260028",\n    "run_attempt": "1",\n    "actor": "Igorr112323",\n    "event": "workflow_dispatch",\n    "sha": "d84899289b8d82132912bcc337e70c5bc71fc6a7",\n    "runner_sha": "d84899289b8d82132912bcc337e70c5bc71fc6a7",\n    "ref": "refs/heads/arena/a09b0669-smarty-chumkov"\n  }\n}\n':
        return {'schema': 'source-mixture-share-v2', 'signal_schema': 'sentence-copy-novelty-v1', 'contract_backend': 'lexical', 'contract_applies_to': ['lexical', 'ensemble'], 'scope': 'Calibrated synthetic sentence-source mixture estimator; NOT proof of AI authorship', 'ai_origin_ground_truth': False, 'fit_split': 'train', 'evaluation_split': 'val', 'curves': {'lexical': {'method': 'bounded-affine-least-squares-v1', 'slope': 1.0, 'intercept': 0.0, 'observations': 60}}, 'validation_accepted': True, 'accepted_backends': {'lexical': True, 'model': False}, 'model_share_status': 'experimental_not_shipped', 'data_version': 'data-v4.1.0', 'approved_data_manifest_sha256': '902f690f40c0a6ba8f30d935b30efddd682617fd66c20c85afab772c4edc2dcb', 'data_freeze_run_url': 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47175887634', 'training_data_sha256': {'train.jsonl': '9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a', 'val.jsonl': 'd2f1bccdbbe822792b8c78ced7380c5ca4518c484d25b76d71b7a344f75016e6'}, 'registry_manifest_sha256': '5df3defdd81eef6e76c1e1e64cf1190fb62eaad32f23f6c4f1441aa52431e5b3', 'training_split': 'train', 'selection_split': 'val', 'protected_data_used_for_selection': False, 'source_mixtures_sha256': '3fdb53b44ac260efb102572989b1d9329a9c85f482dbc3c56100beeded4e0ae4', 'training_source': {'created_utc': '2026-12-04T02:09:03.245764+00:00', 'run_url': 'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/47249260028', 'run_id': '47249260028', 'run_attempt': '1', 'actor': 'Igorr112323', 'event': 'workflow_dispatch', 'sha': 'd84899289b8d82132912bcc337e70c5bc71fc6a7', 'runner_sha': 'd84899289b8d82132912bcc337e70c5bc71fc6a7', 'ref': 'refs/heads/arena/a09b0669-smarty-chumkov'}}
    import io,json
    with io.TextIOWrapper(io.BytesIO(raw), encoding='utf-8') as source:
        return json.loads(source.read())
