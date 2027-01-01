"""Волна 70c: серия X — чистка слабых спанов плюс точечное расширение (plan3.md)."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c
import runner70 as r70

OUT = c.ROOT / "research/rule53-452/outputs/wave70"
SUPPORT_X1 = Fraction = None


def clean(spans):
    return [s for s in spans if s.get("risk", 0.0) >= 0.50]


def x1(spans, answer, document):
    from spanver.russian_stem import russian_stem as stem
    kept = clean(spans)
    return r70.to_spans(r70.widen_to_clause(kept, answer, gate="support_x1", stem=stem,
                                            document=document), kept)


def x2(spans, answer, document):
    kept = clean(spans)
    if not kept:
        return kept
    if max(s.get("risk", 0.0) for s in kept) < 0.90:
        return kept
    start, end = r70.trim(answer, 0, len(answer) - 1)
    ref = max(kept, key=lambda s: s.get("risk", 0.0))
    return [dict(start=start, end=end, risk=ref.get("risk", 0.6),
                 type=ref.get("type", "unsupported_addition"),
                 confidence=ref.get("confidence", 0.6))]


VARIANTS = {"X1": x1, "X2": x2}


def run(rows, base_spans, transform):
    prepared = [transform(base_spans[i], rows[i]["model_output"], rows[i]["document_text"])
                for i in range(len(rows))]
    index = {r["pair_id"]: i for i, r in enumerate(rows)}
    return prepared, lambda pair: prepared[index[pair["pair_id"]]]


def main():
    core = c.load_core()
    raw_cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert raw_cache["train_sha"] == c.TRAIN_SHA and raw_cache["package_sha"] == c.PACKAGE_SHA
    raws = raw_cache["raws"]
    schemes = c.schemes(core)
    base = [c.r53.transform(raws[i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="70c",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA),
                  frozen=dict(variants=list(VARIANTS),
                              thresholds=dict(risk=0.50, support_x1=0.40, risk_x2=0.90),
                              selection="plan.md §4"),
                  core=dict(n_pairs=len(core), variants={}), val150=dict(variants={}))
    for name, transform in VARIANTS.items():
        prepared, call = run(core, base, transform)
        got = r70.measure(core, call, schemes)
        result["core"]["variants"][name] = dict(
            schemes={sch: dict(sum=r70.counters(v["sum"]),
                               folds=[r70.counters(f) for f in v["folds"]]) for sch, v in got.items()},
            predicted_spans=sum(len(p) for p in prepared))
        print("core", name, "готов", flush=True)

    val = [json.loads(line) for line in (c.ROOT / "out/data/val.jsonl").open(encoding="utf-8")
           if line.strip()]
    raw, tmp = c.raw_predictor()
    val_raw = [raw(p) for p in val]
    base_val = [c.r53.transform(val_raw[i], val[i]["model_output"], val[i]["document_text"])
                for i in range(len(val))]
    for name, transform in VARIANTS.items():
        prepared, call = run(val, base_val, transform)
        counter = c.collections.Counter()
        c.add_counts(counter, c.r39.metrics(val, call))
        result["val150"]["variants"][name] = dict(sum=r70.counters(c.finish(counter)),
                                                  n_pairs=len(val),
                                                  predicted_spans=sum(len(p) for p in prepared))
        print("val150", name, "готов", flush=True)
    tmp.cleanup()
    (OUT / "result70c.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                        encoding="utf-8")
    print("записано", OUT / "result70c.json")


if __name__ == "__main__":
    main()
