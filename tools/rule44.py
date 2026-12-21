"""Series 44: sentence-level wu localization over the frozen compact product (tools/rule44.py).

Continuation of series 43b (tools/rule43b.py, closed the answers row on held-351). The
series-43b gate is kept as the base (veto, whole-answer extent, add-side "all numbers
absent"), and a *sentence-level* unsupported-share scorer is added:

  wu(text, document)   same deterministic scorer as tools.rule42.unsupported_share
                       (content stems via spanver.support_windows + russian_stem; window =
                       top-2 document sentences by IDF-weighted stem overlap / (1+0.012*|stems|);
                       wu = |text_stems \ window_stems| / |text_stems|)

  if frozen product returned no spans (unmarked pair; "add side"):
      if all numbers of the answer are absent from the document (series 43b):
          return [whole-answer span]
      return []
  else (flagged pair; "gate side"):
      if wu(answer) <  0.14:   return []                      # veto (series 43b)
      if wu(answer) >= 0.84:   return [whole-answer span]     # whole-answer extent (series 43b)
      passing = sentences (C1: SENTENCE_RE, strip, min 10 chars, inclusive) with
                wu(sentence) >= 0.805, sorted by (-wu, left edge), top 1
      extra   = passing sentences that do NOT overlap any product span
      if extra: return product spans + [sentence span with top-risk product attributes]
      return product spans unchanged                          # no sentence passed

Nothing is added to clean pairs on the gate side; the add side only fires where the frozen
product returned []. The frozen product spanver.product.verify(..., backend='compact') is
untouched; spanver/, weights, package.sha256, docs/protocol.md, data/ and evaluator untouched.

Modes:
  open  measure baseline, series-42b, series-43b and the 44 rule on the two open slices
  dry   same, writing the evidence JSON file
  once  reconstruct held-351 in memory from the pinned git blob, verify digests,
        measure once, write only aggregate counters.

Run with the pinned environment:
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule44 dry --out out/rule44
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule44 once --out out/rule44
"""
import argparse
import datetime
import hashlib
import json
import re
import sys
import tempfile
import zipfile
from collections import Counter
from math import log
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from spanver.support_windows import content, words  # noqa: E402
from spanver.russian_stem import russian_stem  # noqa: E402
from spanver.protocol_candidates import SENTENCE_RE, MIN_FRAGMENT  # noqa: E402
from tools import rule42  # noqa: E402
from tools import rule42b  # noqa: E402
from tools import rule43b  # noqa: E402

VETO_THRESHOLD = rule43b.VETO_THRESHOLD    # 0.14 (series 43b)
WHOLE_THRESHOLD = rule43b.WHOLE_THRESHOLD  # 0.84 (series 43b)
T_LOC = 0.805                              # sentence-level wu threshold for localization
MAX_SPANS = 1                              # max sentence spans added per answer
VARIANT = "nonov"                          # add only sentences not overlapping product spans
T_ADD = None                               # sentence-wu add side disabled (rejected in selection)
ADD_FRAC = rule43b.ADD_FRAC                # 1.0: series-43b add side kept as the base
ADD_MIN_NUMS = rule43b.ADD_MIN_NUMS        # 1
PACKAGE_SHA = rule42.PACKAGE_SHA
METHOD_ID = "series44-sentence-wu-localization-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


def stems(text):
    return rule42.stems(text)


def doc_sentences(doc):
    return rule42.doc_sentences(doc)


class DocScore:
    """Document window index for the wu scorer (same formulas as tools.rule42.unsupported_share)."""

    def __init__(self, document):
        sents = doc_sentences(document)
        self.sent_stems = [stems(t) for t in sents]
        df = Counter(w for s in self.sent_stems for w in s)
        n = len(self.sent_stems)
        self.idf = {w: 1 + log((n + 1) / (df[w] + 1)) for w in df}
        self.default_idf = 1 + log(n + 1)

    def wu(self, text):
        target = stems(text)
        scored = []
        for j, s in enumerate(self.sent_stems):
            hit = target & s
            if not hit:
                continue
            sc = sum(self.idf.get(w, self.default_idf) for w in sorted(hit)) / (1 + .012 * len(s))
            scored.append((sc, j))
        scored.sort(reverse=True)
        top = [j for _, j in scored[:2]]
        window = set().union(*[self.sent_stems[j] for j in top]) if top else set()
        if not target:
            return 1.0
        return len(target - window) / len(target)


def unsupported_share(answer, document):
    return rule42.unsupported_share(answer, document)


def answer_sentences(text, regex=SENTENCE_RE, minlen=MIN_FRAGMENT):
    """C1 rule: SENTENCE_RE, strip whitespace, minimum length 10, inclusive coordinates."""
    out = []
    for m in regex.finditer(text):
        piece = m.group()
        stripped = piece.strip()
        if len(stripped) < minlen:
            continue
        off = piece.find(stripped)
        b = m.start() + (off if off >= 0 else 0)
        out.append((b, b + len(stripped) - 1, stripped))
    return out


def overlaps(a, b):
    return min(a["end"], b["end"]) - max(a["start"], b["start"]) + 1 > 0


def top_risk_span(spans):
    return sorted(spans, key=lambda s: (-float(s.get("risk", 0.0)), int(s["start"]), int(s["end"])))[0]


def whole_span_from_product(spans, answer):
    if not answer or not spans:
        return None
    whole = dict(top_risk_span(spans))
    whole["start"] = 0
    whole["end"] = len(answer) - 1
    return whole


def sentence_spans(passing, attrs):
    return [dict(start=int(s["l"]), end=int(s["r"]), risk=attrs["risk"], type=attrs["type"],
                 confidence=attrs["confidence"]) for s in passing]


def passing_sentences(score, answer, t_loc=T_LOC, max_spans=MAX_SPANS):
    """Sentences with sentence-level wu >= t_loc, by (-wu, left edge), top max_spans."""
    rows = []
    for (l, r, text) in answer_sentences(answer):
        rows.append(dict(l=l, r=r, wu=score.wu(text)))
    passing = [s for s in rows if s["wu"] >= t_loc]
    passing = sorted(passing, key=lambda s: (-s["wu"], s["l"]))[:max_spans]
    return passing


def added_sentences(score, answer, spans, t_loc=T_LOC, max_spans=MAX_SPANS):
    """Passing sentences that do not overlap any frozen-product span (variant 'nonov')."""
    passing = passing_sentences(score, answer, t_loc=t_loc, max_spans=max_spans)
    return [s for s in passing if not any(overlaps(dict(start=s["l"], end=s["r"]), p) for p in spans)]


def transform(spans, answer, document, veto=VETO_THRESHOLD, whole=WHOLE_THRESHOLD,
              t_loc=T_LOC, max_spans=MAX_SPANS, t_add=T_ADD):
    """Series 43b gate + sentence-level wu localization (variant 'nonov')."""
    if not spans:
        if t_add is not None and answer:
            score = DocScore(document)
            passing = passing_sentences(score, answer, t_loc=t_add, max_spans=1)
            if passing:
                s = passing[0]
                return [dict(start=int(s["l"]), end=int(s["r"]), risk=0.5,
                             type="unsupported_addition", confidence=0.5)]
        if rule43b.add_side_fires(answer, document, ADD_FRAC, ADD_MIN_NUMS):
            span = rule43b.add_side_span(answer)
            if span is not None:
                return [span]
        return []
    score = DocScore(document)
    u = score.wu(answer)
    if u < veto:
        return []
    if u >= whole:
        expanded = whole_span_from_product(spans, answer)
        if expanded is not None:
            return [expanded]
    extra = added_sentences(score, answer, spans, t_loc=t_loc, max_spans=max_spans)
    if not extra:
        return list(spans)
    attrs = top_risk_span(spans)
    out = list(spans) + sentence_spans(extra, attrs)
    return out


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


def measure(rows, raw_predictor, label, with_42b=True):
    """One pass over rows: frozen baseline, 42b (optional), 43b reference and the 44 rule; counters only."""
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

    def ruled43(pair):
        return transform_43b(cached(pair), pair["model_output"], pair["document_text"])

    def ruled44(pair):
        return transform(cached(pair), pair["model_output"], pair["document_text"])

    def ruled42(pair):
        return transform_42b(cached(pair), pair["model_output"], pair["document_text"])

    baseline = r39.metrics(rows, raw)
    ref43 = r39.metrics(rows, ruled43)
    ruled_res = r39.metrics(rows, ruled44)

    def verdicts(m):
        return {k: r39.verdict(m, k) for k in ("span_coverage", "span_coverage_1to1", "span_strict")}

    res = dict(label=label, n_pairs=len(rows), baseline=baseline, ref43b=ref43, rule=ruled_res,
               baseline_verdicts=verdicts(baseline), ref43b_verdicts=verdicts(ref43),
               rule_verdicts=verdicts(ruled_res))
    if with_42b:
        ref42 = r39.metrics(rows, ruled42)
        res["ref42b"] = ref42
        res["ref42b_verdicts"] = verdicts(ref42)
    return res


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
               baseline=summarize_block(res["baseline"]),
               ref43b=summarize_block(res["ref43b"]),
               rule=summarize_block(res["rule"]))
    if "ref42b" in res:
        out["ref42b"] = summarize_block(res["ref42b"])
    return out


def print_result(res):
    keys = [("baseline", "base"), ("ref42b", "rule42b"), ("ref43b", "rule43b"), ("rule", "rule44")]
    for key, name in keys:
        if key not in res:
            continue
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
    parser.add_argument("--out", default="out/rule44")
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
            rule="series-43b gate (veto wu<0.14, whole-answer extent wu>=0.84, add-side all-numbers-absent) "
                 "plus sentence-level wu localization: on flagged non-vetoed non-whole pairs, add a span for a "
                 "C1 sentence with sentence wu >= 0.805 (top 1 by wu, left-edge tie-break) that does not overlap "
                 "any product span",
            veto_threshold=VETO_THRESHOLD, whole_threshold=WHOLE_THRESHOLD,
            t_loc=T_LOC, max_spans=MAX_SPANS, variant=VARIANT, t_add=T_ADD,
            add_rule=dict(frac=ADD_FRAC, min_nums=ADD_MIN_NUMS, span="whole", kind="all_answer_numbers_absent"),
            score="wu = 1 - |text_stems ∩ window_stems| / |text_stems|; "
                  "window = top-2 document sentences by IDF-weighted stem overlap / (1+0.012*|stems|); "
                  "applied to the whole answer and to each C1 sentence separately")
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
        res = measure(rows, raw, "held", with_42b=False)
        print_result(res)
        payload = dict(utc=now(), mode="once", method_id=METHOD_ID,
                       package_sha256=PACKAGE_SHA, configuration=configuration,
                       measurement_note="fifth measurement of the held part; all previous ones disclosed "
                                        "(series 40 baseline + pad40@0.34, series 42 wu<0.08, series 42b "
                                        "wu<0.08 + whole@0.86, series 43b wu<0.14 + whole@0.84 + all-numbers-absent); "
                                        "wave 43 did not measure held",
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
