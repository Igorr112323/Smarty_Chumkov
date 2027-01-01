"""Independent re-run of the frozen M7 predicate (tests/test_semantic_acceptance.py section 7).

Uses the fixture verbatim and the frozen match_spans; not the official sealed phase.
"""
import json
import math
import re
import sys

sys.path.insert(0, 'research/rule53-452/work/w69')
import common69 as c
from spanver.evaluate import match_spans

ALLOWED = {"contradiction", "entity", "number", "omission", "scope", "temporal", "unsupported_addition"}
SENT = re.compile(r"[^.!?\n]+[.!?]*")


def sentence_span(answer, span):
    a, b = span
    best = None
    for m in SENT.finditer(answer):
        piece = m.group(0)
        if not piece.strip():
            continue
        lead = len(piece) - len(piece.lstrip())
        trail = len(piece) - len(piece.rstrip())
        s, e = m.start() + lead, m.end() - 1 - trail
        if s <= b and a <= e:
            best = (s, e) if best is None else (min(best[0], s), max(best[1], e))
    return best or span


def variant(step, spans, answer):
    if not spans:
        return spans
    if step == 'E0':
        return spans
    if step == 'E2':
        s, e = sentence_span(answer, (spans[0]['start'], spans[0]['end']))
        return [dict(spans[0], start=s, end=e)]
    return [dict(spans[0], start=0, end=len(answer) - 1)]


def main():
    cases = json.loads((c.ROOT / 'tests/fixtures/semantic_acceptance.json').read_text(encoding='utf8'))['cases']
    verify, tmp = c.product_verify()
    out = {}
    for step in ('E0', 'E2', 'E1'):
        passed = clean_pass = 0
        rows = []
        for case in cases:
            payload = verify(case['answer'], case['document'])
            spans = c.r53.transform(payload['spans'], case['answer'], case['document'])
            spans = variant(step, spans, case['answer'])
            gold = case['oracle_spans']
            matched, used, _ = match_spans(spans, gold)
            semantic = (not spans) if not gold else (matched == len(gold) == len(spans))
            schema = True
            for s in spans:
                a, b = s.get('start'), s.get('end')
                ok = (isinstance(a, int) and not isinstance(a, bool) and isinstance(b, int)
                      and not isinstance(b, bool) and 0 <= a <= b < len(case['answer']))
                risk = s.get('risk')
                conf = s.get('confidence')
                schema = schema and ok and isinstance(risk, (int, float)) and math.isfinite(risk) and 0 <= risk <= 1 \
                    and isinstance(conf, (int, float)) and math.isfinite(conf) and 0 <= conf <= 1 \
                    and s.get('type') in ALLOWED
            share = payload.get('ai_share')
            schema = schema and isinstance(share, (int, float)) and math.isfinite(share) and 0 <= share <= 1
            ok = semantic and schema
            passed += ok
            if not gold and ok:
                clean_pass += 1
            rows.append({'id': case['id'], 'name': case['name'], 'pass': ok, 'semantic': semantic,
                         'schema': schema})
        out[step] = {'passed': passed, 'target': 32, 'clean_pass': clean_pass,
                     'positive_pass': passed - clean_pass, 'missing': 32 - passed,
                     'failed': [r['id'] for r in rows if not r['pass']]}
    tmp.cleanup()
    (c.OUT / 'm7_wave69.json').parent.mkdir(parents=True, exist_ok=True)
    (c.OUT / 'm7_wave69.json').write_text(json.dumps(out, indent=1) + '\n', encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
