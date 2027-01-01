"""Волна 71b: двухпороговая политика P4 (снять слабое, расширить сильное)."""
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c
import runner71 as r71

OUT = c.ROOT / "research/rule53-452/outputs/wave71"
GRID = r71.THRESHOLDS
PAIRS = [(a, b) for a in GRID for b in GRID if a < b]


def apply_p4(r, probs, t1, t2):
    spans = [(s["start"], s["end"]) for s in r.base]

    def share_below(span, t):
        inside = [i for i, tok in enumerate(r.tokens) if tok[1] >= span[0] and tok[0] <= span[1]]
        if not inside:
            return 0.0
        low = sum(1 for i in inside if probs[r.token_sent[i]] is not None and probs[r.token_sent[i]] < t)
        return low / len(inside)

    kept = [s for s in spans if share_below(s, t1) < 0.5]
    justified = {j for j, p in enumerate(probs) if p is not None and p >= t2}
    out = []
    for s, e in kept:
        hit = [j for j in justified if r.sents[j][1] >= s and r.sents[j][0] <= e]
        if hit:
            out.append((min(r.sents[j][0] for j in hit), max(r.sents[j][1] for j in hit)))
        else:
            out.append((s, e))
    out.sort()
    merged = []
    for s, e in out:
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [dict(start=s, end=e, risk=0.6, type="unsupported_addition", confidence=0.6)
            for s, e in merged]


def main():
    stem = __import__("spanver.russian_stem", fromlist=["russian_stem"]).russian_stem
    core = c.load_core()
    cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert cache["train_sha"] == c.TRAIN_SHA and cache["package_sha"] == c.PACKAGE_SHA
    base = [c.r53.transform(cache["raws"][i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    marked = [r71.Row(core[i], base[i], stem) for i in range(len(core))]
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="71b",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w71/plan2.md"),
                  frozen=dict(grid=GRID, pairs=len(PAIRS), policy="P4"),
                  schemes={}, chosen=[])
    for scheme, folds in schemes.items():
        result["schemes"][scheme] = dict(base=dict(folds=[], sum=None), P4=dict(folds=[], sum=None))
        acc = {name: {} for name in ("base", "P4")}
        for k in range(5):
            a_idx, c_idx, t_idx = c.roles(folds, k)
            df, n = r71.document_frequencies([core[i] for i in a_idx], stem)
            xs, ys = [], []
            for i in a_idx:
                mask = marked[i].gold_union()
                for j in range(len(marked[i].sents)):
                    x = r71.features(marked[i], j, df, n)
                    if x is None:
                        continue
                    toks = marked[i].sent_tokens[j]
                    hit = sum(1 for tok in toks
                              if any(marked[i].token_sent[t] == j and tok[1] >= marked[i].tokens[t][1]
                                     and tok[0] <= marked[i].tokens[t][1] for t in mask))
                    xs.append(x)
                    ys.append(1.0 if toks and hit / len(toks) >= 0.5 else 0.0)
            model = r71.train_model(xs, ys)

            best = None
            for t1, t2 in PAIRS:
                preds = {}
                for i in c_idx:
                    probs = r71.sentence_probs(model, marked[i], df, n)
                    preds[core[i]["pair_id"]] = apply_p4(marked[i], probs, t1, t2)
                got = r71.evaluate([core[i] for i in c_idx], preds)
                cov = float(got["span_coverage"]["f1"])
                tok = float(got["token_level"]["f1"])
                fpr = float(got["token_level"]["fpr"] or 0.0)
                key = (fpr <= 0.40, cov, tok)
                if best is None or key > best[0]:
                    best = (key, (t1, t2))
            t1, t2 = best[1]
            result["chosen"].append(dict(scheme=scheme, fold=k, t1=t1, t2=t2))
            for i in t_idx:
                probs = r71.sentence_probs(model, marked[i], df, n)
                marked[i]._p4 = apply_p4(marked[i], probs, t1, t2)
            for name in ("base", "P4"):
                preds = {}
                for i in t_idx:
                    preds[core[i]["pair_id"]] = base[i] if name == "base" else marked[i]._p4
                got = r71.evaluate([core[i] for i in t_idx], preds)
                result["schemes"][scheme][name]["folds"].append(
                    {lvl: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for lvl, v in got.items()})
                for lvl, v in got.items():
                    slot = acc[name].setdefault(lvl, dict(tp=0, fp=0, fn=0, tn=0))
                    for f in ("tp", "fp", "fn", "tn"):
                        slot[f] += v[f]
            print(scheme, "фолд", k, "t1,t2 =", (t1, t2), flush=True)
        for name in ("base", "P4"):
            result["schemes"][scheme][name]["sum"] = acc[name]
    (OUT / "result71b.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8")
    print("записано", OUT / "result71b.json")


if __name__ == "__main__":
    main()
