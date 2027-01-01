"""Волна 70b: серия V (снятие слабых спанов и точечное расширение при высоком риске)."""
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


def token_count(answer, span):
    return len([m for m in r70.TOKEN.finditer(answer)
                if m.start() <= span["end"] and m.end() - 1 >= span["start"]])


def v1(spans, answer, document):
    return [s for s in spans if s.get("risk", 0.0) >= 0.50]


def v2(spans, answer, document):
    return [s for s in spans if s.get("risk", 0.0) >= 0.60]


def v3(spans, answer, document):
    out = []
    for s in spans:
        risk = s.get("risk", 0.0)
        if risk < 0.50 and token_count(answer, s) < 4:
            continue
        out.append(s)
    return out


def v4(spans, answer, document):
    if not spans:
        return spans
    if max(s.get("risk", 0.0) for s in spans) < 0.90:
        return spans
    start, end = r70.trim(answer, 0, len(answer) - 1)
    ref = max(spans, key=lambda s: s.get("risk", 0.0))
    return [dict(start=start, end=end, risk=ref.get("risk", 0.6),
                 type=ref.get("type", "unsupported_addition"),
                 confidence=ref.get("confidence", 0.6))]


VARIANTS = {"V1": v1, "V2": v2, "V3": v3, "V4": v4}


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

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="70b",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA),
                  frozen=dict(variants=list(VARIANTS), thresholds=dict(risk_v1=0.50, risk_v2=0.60,
                                                                       risk_v4=0.90, short_tokens=4),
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
    (OUT / "result70b.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                        encoding="utf-8")
    print("записано", OUT / "result70b.json")


if __name__ == "__main__":
    main()
