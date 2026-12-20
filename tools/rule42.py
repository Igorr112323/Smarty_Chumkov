"""Series 42: claim-substantiation veto over the frozen compact product (tools/rule42.py).

Method (see docs/reports/release42/plan.md): treat each answer as a set of checkable
claims; for every answer the best document fragment is retrieved (IDF-weighted
content-stem overlap over document sentences, top-2 window); the *unsupported share*
is the fraction of the answer's content stems absent from that window. If the
frozen product flagged a pair but the answer's unsupported share is below the
preregistered threshold (WU_THRESHOLD), the flag is vetoed (no spans returned).
Nothing is ever added: the rule only drops flags that the document substantially
supports. spanver/, weights, package.sha256, evaluator and data/ are untouched.

Modes:
  open  measure the frozen baseline and the rule on the two open slices
        (val 150 from out/data/val.jsonl and gold_v3+mfava 551 from out/data/train.jsonl);
  dry   same two slices, writing the evidence JSON file;
  once  reconstruct held-351 in memory from the pinned git blob, verify both
        SHA-256 digests, measure once, and write only aggregate counters.

Run with the pinned environment (numpy not needed for this module, but the
series protocol requires the same interpreter):
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule42 dry
  PYTHONHASHSEED=0 /tmp/venv_pin/bin/python -m tools.rule42 once
"""
import argparse
import datetime
import hashlib
import json
import os
from collections import Counter
from math import log
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from spanver.support_windows import content, words
from spanver.russian_stem import russian_stem

WU_THRESHOLD = 0.08
PACKAGE_SHA = "d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec"
SOURCE_BLOB = "f6a99da1cdd1f86ede235d6a2cd3a37db41c4a1c"
SOURCE_SHA = "910398513413d8a2896fdc8e1d13b716220ce0199a81c29cd39472e87951a9e5"
HELD_SHA = "27be1f7e2ab2576764b57c5e8f74b733eec30145cc6ce39e61ffcd69658ea981"
HELD_BYTES = 2394677
REQUIRED = dict(span_f1=0.50, token_f1=0.50, token_fpr=0.40, answer_f1=0.50, answer_fpr=0.40)
METHOD_ID = "series42-claim-veto-v1"


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def sha(content_bytes):
    return hashlib.sha256(content_bytes).hexdigest()


def stems(text):
    out = set()
    for w in content(words(text)):
        out.add(russian_stem(w))
    return out


def doc_sentences(doc):
    out = []
    for m in re.finditer(r'[^.!?\n]+[.!?]*', doc):
        t = m.group().strip()
        if len(t) >= 5:
            out.append(t)
    return out


def unsupported_share(answer, document):
    """Fraction of the answer's content stems absent from the best document window."""
    sents = doc_sentences(document)
    sent_stems = [stems(t) for t in sents]
    df = Counter(w for s in sent_stems for w in s)
    n = len(sent_stems)
    idf = {w: 1 + log((n + 1) / (df[w] + 1)) for w in df}
    default_idf = 1 + log(n + 1)
    target = stems(answer)
    scored = []
    for j, s in enumerate(sent_stems):
        hit = target & s
        if not hit:
            continue
        sc = sum(idf.get(w, default_idf) for w in sorted(hit)) / (1 + .012 * len(s))
        scored.append((sc, j))
    scored.sort(reverse=True)
    top = [j for _, j in scored[:2]]
    window = set().union(*[sent_stems[j] for j in top]) if top else set()
    if not target:
        return 1.0
    return len(target - window) / len(target)


def transform(spans, answer, document, threshold=WU_THRESHOLD):
    """Veto a flagged pair when the whole answer is substantiated by the document."""
    if not spans:
        return []
    if unsupported_share(answer, document) < threshold:
        return []
    return list(spans)


def raw_predictor_for(verify):
    def predictor(pair):
        return verify(pair["model_output"], pair["document_text"], backend="compact")["spans"]
    return predictor


def load_open_rows():
    val = [json.loads(l) for l in open(ROOT / "out/data/val.jsonl", encoding="utf-8") if l.strip()]
    train = [json.loads(l) for l in open(ROOT / "out/data/train.jsonl", encoding="utf-8") if l.strip()]
    g3 = [r for r in train if r.get("source_dataset") in ("gold_v3", "mfava_train_v3")]
    return val, g3


def load_held_rows():
    raw = subprocess.check_output(["git", "-c", "credential.interactive=false", "cat-file", "blob", SOURCE_BLOB])
    if sha(raw) != SOURCE_SHA:
        raise SystemExit("source blob digest mismatch")
    source = [json.loads(line) for line in raw.split(b"\n") if line.strip()]
    from tools.data_quality import (repair_text_and_union, reconcile_positive_annotations)
    selected = [dict(repair_text_and_union(r), split="held", original_split=r["split"])
                for r in source if r.get("split") in ("test", "extra")]
    rows = reconcile_positive_annotations(selected)
    return rows


def measure(rows, raw_predictor, label):
    """Two passes over the same rows: frozen baseline and the rule (counters only)."""
    import tools.rule39 as r39
    cache = {}

    def raw(pair):
        spans = raw_predictor(pair)
        cache[pair["pair_id"]] = spans
        return spans

    def ruled(pair):
        raw_spans = cache.get(pair["pair_id"])
        if raw_spans is None:
            raw_spans = raw(pair)
        return transform(raw_spans, pair["model_output"], pair["document_text"])

    baseline = r39.metrics(rows, raw)
    ruled_res = r39.metrics(rows, ruled)
    return dict(label=label, n_pairs=len(rows), baseline=baseline, rule=ruled_res,
                baseline_verdicts={k: r39.verdict(baseline, k) for k in
                                   ("span_coverage", "span_coverage_1to1", "span_strict")},
                rule_verdicts={k: r39.verdict(ruled_res, k) for k in
                               ("span_coverage", "span_coverage_1to1", "span_strict")})


def summarize(res):
    b, r = res["baseline"], res["rule"]
    out = {}
    for key, label in (("span_coverage", "cov"), ("span_coverage_1to1", "cov1to1"), ("span_strict", "strict"),
                       ("token_level", "tok"), ("pair_existence", "ans")):
        out[label] = dict(base=dict(tp=b[key]["tp"], fp=b[key]["fp"], fn=b[key]["fn"], f1=b[key]["f1"],
                                    fpr=b[key]["fpr"]),
                          rule=dict(tp=r[key]["tp"], fp=r[key]["fp"], fn=r[key]["fn"], f1=r[key]["f1"],
                                    fpr=r[key]["fpr"]))
    return out


def print_result(res):
    for label, m in (("base", res["baseline"]), ("rule", res["rule"])):
        print(f'{res["label"]:6s} {label} coverage {m["span_coverage"]["f1"]:.4f} '
              f'({m["span_coverage"]["tp"]}/{m["span_coverage"]["fp"]}/{m["span_coverage"]["fn"]}) '
              f'1to1 {m["span_coverage_1to1"]["f1"]:.4f} strict {m["span_strict"]["f1"]:.4f} '
              f'tok {m["token_level"]["f1"]:.4f}/{m["token_level"]["fpr"]:.4f} '
              f'ans {m["pair_existence"]["f1"]:.4f}/{m["pair_existence"]["fpr"]:.4f}', flush=True)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("open", "dry", "once"))
    parser.add_argument("--out", default="out/rule42")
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
        if opts.mode in ("open", "dry"):
            val, g3 = load_open_rows()
            res_val = measure(val, raw, "val")
            res_g3 = measure(g3, raw, "g3")
            print_result(res_val)
            print_result(res_g3)
            payload = dict(utc=now(), mode=opts.mode, method_id=METHOD_ID, wu_threshold=WU_THRESHOLD,
                           package_sha256=PACKAGE_SHA, configuration=dict(
                               rule="veto the frozen compact flag when the whole answer's unsupported "
                                    "content-stem share over the best document window < threshold",
                               threshold=WU_THRESHOLD,
                               score="1 - |answer_stems ∩ window_stems| / |answer_stems|; "
                                     "window = top-2 document sentences by IDF-weighted stem overlap / (1+0.012*|stems|)"),
                           open_slices=dict(val150=dict(summary=summarize(res_val), full=res_val),
                                            gold_v3_551=dict(summary=summarize(res_g3), full=res_g3)))
            if opts.mode == "dry":
                out = ROOT / (opts.out + "_open.json")
                out.parent.mkdir(parents=True, exist_ok=True)
                out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
                print("wrote", out)
            return
        rows = load_held_rows()
        res = measure(rows, raw, "held")
        print_result(res)
        payload = dict(utc=now(), mode="once", method_id=METHOD_ID, wu_threshold=WU_THRESHOLD,
                       package_sha256=PACKAGE_SHA,
                       provenance=dict(source_blob=SOURCE_BLOB, source_sha256=SOURCE_SHA,
                                       held_sha256=HELD_SHA, held_bytes=HELD_BYTES,
                                       manifest_held_sha256=registry["outputs"]["held351_v4.jsonl"]["sha256"],
                                       manifest_held_bytes=registry["outputs"]["held351_v4.jsonl"]["bytes"]),
                       held351=dict(summary=summarize(res), full=res))
        out = ROOT / (opts.out + "_once.json")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print("wrote", out)
    finally:
        work.cleanup()


if __name__ == "__main__":
    main()
