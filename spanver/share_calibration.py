"""Empirical source-mixture calibration, NOT a true AI-authorship estimator.

Separate lexical/model curves are fitted by CI on synthetic train mixtures,
validated on source-disjoint val mixtures. No five hard-coded points and no
mean head risk. A missing curve is an explicitly uncalibrated bounded signal.
"""
import json
from pathlib import Path

FILE = Path(__file__).with_name('share_calibration.json')


def fit(observations):
    if len(observations) < 3:
        raise ValueError('share calibration requires observed mixtures')
    xs, ys = zip(*observations)
    mx, my = sum(xs)/len(xs), sum(ys)/len(ys)
    variance = sum((x-mx)**2 for x in xs)
    if variance <= 0:
        raise ValueError('source-mixture signal is not identifiable')
    slope = sum((x-mx)*(y-my) for x,y in observations)/variance
    if slope <= 0:
        raise ValueError('mixture signal must correlate positively with response-source share')
    return {'method':'bounded-affine-least-squares-v1','slope':slope,'intercept':my-slope*mx,'observations':len(xs)}


def predict(raw, backend='lexical', payload=None):
    value = max(0., min(1., raw))
    if payload is None:
        if not FILE.is_file():
            return round(value,4)
        payload = json.loads(FILE.read_text(encoding='utf-8'))['curves'][backend]
    return round(max(0., min(1., payload['intercept']+payload['slope']*value)),4)


def model_signal(lexical_raw, token_rows):
    # A document-grounding signal, never the mean hallucination-head risk.
    # Overlap dominates to keep source signal interpretable; cosine contributes
    # frozen contextual evidence. These fixed coefficients are declared before
    # mixture generation, not fitted against the validation mixtures.
    cosine_deficit = sum((1.-r['values'][2])/2 for r in token_rows)/max(1,len(token_rows))
    return .8*lexical_raw + .2*cosine_deficit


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


def validation_accepted():
    # Older CI configs deliberately omit acceptance; missing proof is false.
    return bool(FILE.is_file() and json.loads(FILE.read_text(encoding='utf-8')).get('validation_accepted') is True)
