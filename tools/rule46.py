"""Series 46: composite sentence score + working-point re-optimisation (tools/rule46.py).

Continuation of series 45 (negative, held not improved: fragments 0.4515, tokens 0.4663).
The answers row is closed with spare (F1 0.6316 >= 0.50, FPR 0.3720 <= 0.40); this wave
spends that spare on completeness: constraints are tightened to answers F1 >= 0.55,
answers FPR <= 0.385 and token FPR <= 0.385 on both open slices.

Selected on open slices only (val-150 + gold_v3-551), see docs/reports/release46/plan.md:
  base gate = series 43b (pure wu: veto wu < 0.14, whole-answer extent wu >= 0.84,
  add-side all-numbers-absent); localisation variant nonov, max_spans = 1,
  t_loc = 0.805, composite sentence score

  score(sentence) = wu(sentence)
                    - a * [sentence contains a number absent from document numbers]
                    - b * [negation differs from the top-2 document window]
                    - c * [confidence booster absent from the window]

  a = 0.10, b = 0, c = 0, t_veto = 0.14, t_loc = 0.805, max_spans = 1.

The composite score is used ONLY for ranking/selecting sentence candidates inside an
already flagged non-vetoed non-whole pair; the veto and the whole-answer extent use the
pure wu of the whole answer, and the add side on unmarked pairs is series 43b.

The chosen configuration differs coordinate-wise from tools/rule44.py on exactly two
open pairs (val sber000296, g3 rusci000260): the number penalty removes one false
sentence span on each (both pairs are clean, gold_n = 0). Criteria: min margin on
fragments/tokens F1 over both slices +0.041045 (wave 44 pure: +0.040037); D1 in all 5
doc-isolated folds; partial-gold fold deltas all >= 0.

Modes:
  open  measure baseline, 42b, 43b, 44 and the 46 rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests,
        measure once, write only aggregate counters.

Run with the pinned environment:
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule46 dry --out out/rule46
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule46 once --out out/rule46
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import rule42  # noqa: E402
from tools import rule42b  # noqa: E402
from tools import rule43b  # noqa: E402
from tools import rule44  # noqa: E402

VETO_THRESHOLD = 0.14
WHOLE_THRESHOLD = 0.84
T_LOC = 0.805
MAX_SPANS = 1
WEIGHT_NUM = 0.10      # a: sentence has a number absent from the document numbers
WEIGHT_NEG = 0.0       # b: negation differs from the top-2 window (rejected in selection)
WEIGHT_BOOST = 0.0     # c: confidence booster absent in the window (flat, kept 0)
ADD_FRAC = rule43b.ADD_FRAC
ADD_MIN_NUMS = rule43b.ADD_MIN_NUMS
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series46-composite-wu-currency-v1"

NEG_WORDS = {"не", "нет", "ни", "без", "кроме", "невозможно", "нельзя", "отсутствует",
             "отсутствуют", "никогда", "ничто", "никто", "нисколько"}
BOOST_WORDS = {"всегда", "никогда", "все", "всё", "вся", "весь", "каждый", "каждая",
               "каждое", "любой", "любая", "любое", "единственный", "единственная", "точно",
               "абсолютно", "полностью", "обязательно", "несомненно", "доказано", "доказал",
               "впервые", "навсегда", "безусловно", "совершенно", "полный", "полная"}
_WORD_RE = re.compile(r"[а-яё]+")


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


class DocScore(rule44.DocScore):
    """Same deterministic wu scorer as tools.rule42.unsupported_share."""


def _words(text):
    return _WORD_RE.findall((text or "").lower())


def has_neg(text):
    return any(w in NEG_WORDS for w in _words(text))


def has_boost(text):
    return any(w in BOOST_WORDS for w in _words(text))


def window_texts(document, score, sentence_text):
    """Top-2 document sentences for the sentence text under the same scorer."""
    target = rule44.stems(sentence_text)
    scored = []
    for j, s in enumerate(score.sent_stems):
        hit = target & s
        if not hit:
            continue
        sc = sum(score.idf.get(w, score.default_idf) for w in sorted(hit)) / (1 + .012 * len(s))
        scored.append((sc, j))
    scored.sort(reverse=True)
    doc_sents = rule42.doc_sentences(document)
    return " ".join(doc_sents[j] for _, j in scored[:2])


def sentence_score(score, document, text, doc_numbers_cache=None):
    """Composite sentence score: wu minus penalties for hard mismatches with the document."""
    wu = score.wu(text)
    penalty = 0.0
    if WEIGHT_NUM:
        if rule43b.numbers(text) - (doc_numbers_cache if doc_numbers_cache is not None
                                    else rule43b.numbers(document)):
            penalty += WEIGHT_NUM
    if WEIGHT_NEG or WEIGHT_BOOST:
        window = window_texts(document, score, text)
        if WEIGHT_NEG and has_neg(text) != has_neg(window):
            penalty += WEIGHT_NEG
        if WEIGHT_BOOST and has_boost(text) and not has_boost(window):
            penalty += WEIGHT_BOOST
    return wu - penalty


def ranking_sentences(score, answer, document, t_loc=T_LOC, max_spans=MAX_SPANS):
    """C1 sentences with composite score >= t_loc, sorted (-score, left, right), top max_spans."""
    doc_nums = rule43b.numbers(document) if WEIGHT_NUM else None
    rows = []
    for (l, r, text) in rule44.answer_sentences(answer):
        rows.append(dict(l=l, r=r, score=sentence_score(score, document, text, doc_nums)))
    ordered = sorted(rows, key=lambda x: (-x["score"], x["l"], x["r"]))
    if t_loc is not None:
        ordered = [x for x in ordered if x["score"] >= t_loc]
    return ordered[:max_spans]


def transform(spans, answer, document, veto=VETO_THRESHOLD, whole=WHOLE_THRESHOLD,
              t_loc=T_LOC, max_spans=MAX_SPANS):
    """Series 43b gate + composite sentence ranking (variant nonov)."""
    if not spans:
        if rule43b.add_side_fires(answer, document, ADD_FRAC, ADD_MIN_NUMS):
            span = rule43b.add_side_span(answer)
            if span is not None:
                return [span]
        return []
    score = DocScore(document)
    u = score.wu(answer)                       # pure wu: veto and whole extent
    if u < veto:
        return []
    if u >= whole:
        expanded = rule44.whole_span_from_product(spans, answer)
        if expanded is not None:
            return [expanded]
    passing = ranking_sentences(score, answer, document, t_loc=t_loc, max_spans=max_spans)
    chosen = []
    lp = [(int(p["start"]), int(p["end"])) for p in spans]
    for c in passing:
        cand = (int(c["l"]), int(c["r"]))
        if any(rule44.overlaps(dict(start=cand[0], end=cand[1]),
                               dict(start=s[0], end=s[1])) for s in lp):
            continue
        if any(rule44.overlaps(dict(start=cand[0], end=cand[1]),
                               dict(start=s[0], end=s[1])) for s in chosen):
            continue
        chosen.append(cand)
    if not chosen:
        return list(spans)
    attrs = rule44.top_risk_span(spans)
    return list(spans) + [dict(start=l, end=r, risk=attrs["risk"], type=attrs["type"],
                               confidence=attrs["confidence"]) for l, r in chosen]


def transform_44(spans, answer, document):
    return rule44.transform(spans, answer, document)


def transform_43b(spans, answer, document):
    return rule43b.transform(spans, answer, document)


def transform_42b(spans, answer, document):
    return rule42b.transform(spans, answer, document)


def raw_predictor_for(verify):
    return rule42.raw_predictor_for(verify)


def load_open_rows():
    return rule42.load_open_rows()


def load_held_rows():
    return rule42.load_held_rows()


def measure(rows, raw_predictor, label):
    """One pass over rows: baseline, 42b, 43b, 44 references and the 46 rule; counters only."""
    import tools.rule39 as r39
    cache = {}

    def raw(pair):
        spans = raw_predictor(pair)
        cache[pair["pair_id"]] = spans
        return spans

    def cached(pair):
        spans = cache.get(pair["pair_id"])
        if spans is None:
            spans = raw(pair)
        return spans

    def ruled46(pair):
        return transform(cached(pair), pair["model_output"], pair["document_text"])

    def ruled44(pair):
        return transform_44(cached(pair), pair["model_output"], pair["document_text"])

    def ruled43(pair):
        return transform_43b(cached(pair), pair["model_output"], pair["document_text"])

    def ruled42(pair):
        return transform_42b(cached(pair), pair["model_output"], pair["document_text"])

    def verdicts(m):
        return {k: r39.verdict(m, k) for k in ("span_coverage", "span_coverage_1to1", "span_strict")}

    baseline = r39.metrics(rows, raw)
    ruled_res = r39.metrics(rows, ruled46)
    ref42 = r39.metrics(rows, ruled42)
    ref43 = r39.metrics(rows, ruled43)
    ref44 = r39.metrics(rows, ruled44)
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                ref42b=ref42, ref43b=ref43, ref44=ref44,
                baseline_verdicts=verdicts(baseline), rule_verdicts=verdicts(ruled_res),
                ref42b_verdicts=verdicts(ref42), ref43b_verdicts=verdicts(ref43),
                ref44_verdicts=verdicts(ref44))


def summarize_block(m):
    return dict(
        cov=dict(tp=m["span_coverage"]["tp"], fp=m["span_coverage"]["fp"], fn=m["span_coverage"]["fn"],
                 f1=m["span_coverage"]["f1"]),
        cov1to1=dict(tp=m["span_coverage_1to1"]["tp"], fp=m["span_coverage_1to1"]["fp"],
                     fn=m["span_coverage_1to1"]["fn"], f1=m["span_coverage_1to1"]["f1"]),
        strict=dict(tp=m["span_strict"]["tp"], fp=m["span_strict"]["fp"], fn=m["span_strict"]["fn"],
                    f1=m["span_strict"]["f1"]),
        tok=dict(tp=m["token_level"]["tp"], fp=m["token_level"]["fp"], fn=m["token_level"]["fn"],
                 tn=m["token_level"]["tn"], f1=m["token_level"]["f1"], fpr=m["token_level"]["fpr"]),
        ans=dict(tp=m["pair_existence"]["tp"], fp=m["pair_existence"]["fp"], fn=m["pair_existence"]["fn"],
                 tn=m["pair_existence"]["tn"], f1=m["pair_existence"]["f1"], fpr=m["pair_existence"]["fpr"]),
    )


def summarize(res):
    out = dict(label=res["label"], n_pairs=res["n_pairs"],
               baseline=summarize_block(res["baseline"]), rule=summarize_block(res["rule"]))
    for key in ("ref42b", "ref43b", "ref44"):
        out[key] = summarize_block(res[key])
    return out


def print_result(res):
    for key, name in (("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"),
                      ("ref44", "rule44"), ("rule", "rule46")):
        m = res[key]
        print(f'{res["label"]:6s} {name:7s} coverage {m["span_coverage"]["f1"]:.4f} '
              f'({m["span_coverage"]["tp"]}/{m["span_coverage"]["fp"]}/{m["span_coverage"]["fn"]}) '
              f'1to1 {m["span_coverage_1to1"]["f1"]:.4f} strict {m["span_strict"]["f1"]:.4f} '
              f'({m["span_strict"]["tp"]}/{m["span_strict"]["fp"]}/{m["span_strict"]["fn"]}) '
              f'tok {m["token_level"]["f1"]:.4f}/{m["token_level"]["fpr"]:.4f} '
              f'({m["token_level"]["tp"]}/{m["token_level"]["fp"]}/{m["token_level"]["fn"]}/{m["token_level"]["tn"]}) '
              f'ans {m["pair_existence"]["f1"]:.4f}/{m["pair_existence"]["fpr"]:.4f} '
              f'({m["pair_existence"]["tp"]}/{m["pair_existence"]["fp"]}/{m["pair_existence"]["fn"]}/{m["pair_existence"]["tn"]})',
              flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("open", "dry", "once"))
    parser.add_argument("--out", default="out/rule46")
    opts = parser.parse_args(argv)
    archive = ROOT / "out/tmpbuild/spanver-0.2.3.zip"
    registry = json.loads((ROOT / "data/frozen_manifest.json").read_bytes())
    if not archive.is_file() or sha(archive.read_bytes()) != PACKAGE_SHA:
        raise SystemExit("package missing or SHA mismatch: build with python3 -m tools.build_package --out out/tmpbuild")
    work = tempfile.TemporaryDirectory()
    try:
        with zipfile.ZipFile(archive) as z:
            z.extractall(work.name)
        sys.path.insert(0, work.name)
        from spanver.product import verify
        raw = raw_predictor_for(verify)
        configuration = dict(
            rule="series-43b gate (pure wu: veto wu<0.14, whole-answer extent wu>=0.84, add-side "
                 "all-numbers-absent) plus sentence localisation (variant nonov, max_spans 1): "
                 "score(sentence) = wu(sentence) - a*[other number] - b*[negation differs from "
                 "top-2 window] - c*[confidence booster absent in window]; a=0.10, b=0, c=0; "
                 "C1 sentences with score >= 0.805, sorted (-score, left, right), first 1, dropped "
                 "if overlapping a product span",
            veto_threshold=VETO_THRESHOLD, whole_threshold=WHOLE_THRESHOLD,
            t_loc=T_LOC, max_spans=MAX_SPANS,
            weights=dict(a=WEIGHT_NUM, b=WEIGHT_NEG, c=WEIGHT_BOOST),
            composite_scope="ranking of sentence candidates inside an already flagged non-vetoed "
                            "non-whole pair only; add side stays series 43b",
            add_rule=dict(frac=ADD_FRAC, min_nums=ADD_MIN_NUMS, span="whole", kind="all_answer_numbers_absent"))
        if opts.mode in ("open", "dry"):
            val, g3 = load_open_rows()
            res_val = measure(val, raw, "val")
            res_g3 = measure(g3, raw, "g3")
            print_result(res_val)
            print_result(res_g3)
            payload = dict(utc=now(), mode=opts.mode, method_id=METHOD_ID,
                           package_sha256=PACKAGE_SHA, configuration=configuration,
                           open_slices=dict(val150=dict(summary=summarize(res_val), full=res_val),
                                            gold_v3_551=dict(summary=summarize(res_g3), full=res_g3)))
            if opts.mode == "dry":
                out = ROOT / (opts.out + "_open.json")
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                               encoding="utf-8")
                print("wrote", out)
            return
        rows = load_held_rows()
        res = measure(rows, raw, "held")
        print_result(res)
        payload = dict(utc=now(), mode="once", method_id=METHOD_ID,
                       package_sha256=PACKAGE_SHA, configuration=configuration,
                       measurement_note="seventh measurement of the held part; all previous ones disclosed "
                                        "(series 40 baseline + pad40@0.34; series 42 wu<0.08; series 42b "
                                        "wu<0.08 + whole@0.86; series 43b wu<0.14 + whole@0.84 + "
                                        "all-numbers-absent; series 44 sentence wu>=0.805 nonov ms=1; "
                                        "series 45 identical to 44); wave 43 did not measure held. The chosen "
                                        "wave-46 configuration differs from rule44 on 2 open pairs "
                                        "(val sber000296, g3 rusci000260).",
                       provenance=dict(source_blob=rule42.SOURCE_BLOB, source_sha256=rule42.SOURCE_SHA,
                                       held_sha256=rule42.HELD_SHA, held_bytes=rule42.HELD_BYTES,
                                       manifest_held_sha256=registry["outputs"]["held351_v4.jsonl"]["sha256"],
                                       manifest_held_bytes=registry["outputs"]["held351_v4.jsonl"]["bytes"]),
                       held351=dict(summary=summarize(res), full=res))
        out = ROOT / (opts.out + "_once.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                       encoding="utf-8")
        print("wrote", out)
    finally:
        work.cleanup()


if __name__ == "__main__":
    main()
