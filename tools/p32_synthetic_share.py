"""P32 authored source-mixture calibration demo; no corpus, VAL or held IO.

Sentence-source labels are scripted for this illustration, not AI authorship.
Run with the extracted shipped package on PYTHONPATH; no model or fit is changed.
"""
import json
from spanver.module import verify
from spanver.share_calibration import copy_novelty, fit, predict


def mixture(group, ai_units):
    # Each unit is a whole sentence; its text and source label are invented.
    document_units = [f'{group} документ содержит пункт номер {i}.' for i in range(4)]
    simulated_response_units = [f'{group} ответ добавляет утверждение номер {i}.' for i in range(4)]
    document = '\n'.join(document_units)
    answer = '\n'.join(document_units[:4-ai_units] + simulated_response_units[:ai_units])
    return answer, document


def main():
    observed = []
    for n in range(5):
        a, d = mixture('Калибровка', n)
        observed.append((copy_novelty(a, d), n / 4))
    curve = fit(observed)
    checks = []
    for n in range(5):
        answer, document = mixture('Проверка', n)
        raw = copy_novelty(answer, document)
        output = verify(answer, document)
        checks.append({'source_fraction': n / 4, 'copy_novelty': raw,
                       'fresh_fit_prediction': predict(raw, payload=curve),
                       'shipped_ai_share': output['ai_share'],
                       'shipped_calibrated': output['meta']['ai_share_calibrated'],
                       'shipped_estimator': output['meta']['ai_share_estimator']})
    print(json.dumps({'scenario':'authored sentences, four per answer; independent wording groups for fit and demonstration',
        'target':'fraction of answer sentence units labelled simulated-response rather than copied document',
        'truth_limit':'script-defined source labels; not verified human versus AI authorship',
        'fit_curve':curve,'rows':checks,'uses_VAL_or_held':False},ensure_ascii=False,indent=2))

if __name__ == '__main__': main()
