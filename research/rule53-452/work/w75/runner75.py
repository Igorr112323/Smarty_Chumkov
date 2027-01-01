"""Волна 75: P1-вето на уровне предложения, затем бюджетное расширение top-q по риску."""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w71"))
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c
import runner71 as r71

OUT = c.ROOT / "research/rule53-452/outputs/wave75"
OUT.mkdir(parents=True, exist_ok=True)
TOKEN = re.compile(r"\S+")
T_GRID = r71.THRESHOLDS
Q_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
CAP_GRID = [10, 20, 30, 50]


def veto(rows_marked, probs_by_i, base, rows, t):
    out = {}
    for i in rows:
        probs = probs_by_i[i]
        kept = []
        for span in base[i]:
            inside = [k for k, tok in enumerate(rows_marked[i].tokens)
                      if tok[1] >= span["start"] and tok[0] <= span["end"]]
            if inside:
                low = sum(1 for k in inside
                          if probs[rows_marked[i].token_sent[k]] is not None
                          and probs[rows_marked[i].token_sent[k]] < t)
                if low / len(inside) >= 0.5:
                    continue
            kept.append(span)
        out[i] = kept
    return out


def flagged(spans, answer):
    return sum(1 for m in TOKEN.finditer(answer)
               if any(s["start"] <= m.start() and m.end() - 1 <= s["end"] for s in spans))


def expand_rank(kept, rows, answer_of, q, cap=None):
    scored = sorted(((max([s.get("risk", 0.0) for s in kept[i]] or [0.0]), i) for i in rows),
                    reverse=True)
    take = int(round(q * len(rows)))
    chosen = set()
    for _, i in scored[:take]:
        if not kept[i]:
            continue
        if cap is not None and flagged(kept[i], answer_of[i]) > cap:
            continue
        chosen.add(i)
    out = {}
    for i in rows:
        if i in chosen:
            ref = max(kept[i], key=lambda s: s.get("risk", 0.0))
            out[i] = [dict(start=0, end=len(answer_of[i]) - 1, risk=ref.get("risk", 0.6),
                           type=ref.get("type", "unsupported_addition"),
                           confidence=ref.get("confidence", 0.6))]
        else:
            out[i] = kept[i]
    return out


def evaluate(rows, predictions):
    counter = c.collections.Counter()
    c.add_counts(counter, c.r39.metrics(rows, lambda pair: predictions[pair["pair_id"]]))
    return c.finish(counter)


def main():
    stem = __import__("spanver.russian_stem", fromlist=["russian_stem"]).russian_stem
    core = c.load_core()
    cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert cache["train_sha"] == c.TRAIN_SHA and cache["package_sha"] == c.PACKAGE_SHA
    base = [c.r53.transform(cache["raws"][i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    marked = [r71.Row(core[i], base[i], stem) for i in range(len(core))]
    answer_of = [row["model_output"] for row in core]
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="75",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w75/plan.md"),
                  frozen=dict(t_grid=T_GRID, q_grid=Q_GRID, cap_grid=CAP_GRID),
                  schemes={}, chosen=[])
    for scheme, folds in schemes.items():
        names = ("base", "K1", "K2")
        result["schemes"][scheme] = {name: dict(folds=[], sum=None) for name in names}
        acc = {name: {} for name in names}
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

            probs = {i: r71.sentence_probs(model, marked[i], df, n) for i in set(c_idx) | set(t_idx)}
            best_t = None
            for t in T_GRID:
                kept = veto(marked, probs, base, c_idx, t)
                preds = {core[i]["pair_id"]: kept[i] for i in c_idx}
                got = evaluate([core[i] for i in c_idx], preds)
                fpr = float(got["token_level"]["fpr"] or 0.0)
                if fpr <= 0.30:
                    key = (float(got["token_level"]["f1"]), -t)
                    if best_t is None or key > best_t[0]:
                        best_t = (key, t)
            if best_t is None:
                best_t = ((0.0, 0.0), T_GRID[0])
            t = best_t[1]
            kept_c = veto(marked, probs, base, c_idx, t)
            chosen = dict(t=t)
            for name in ("K1", "K2"):
                best = None
                for q in Q_GRID:
                    caps = [None] if name == "K1" else CAP_GRID
                    for cap in caps:
                        expanded = expand_rank(kept_c, c_idx, answer_of, q, cap)
                        preds = {core[i]["pair_id"]: expanded[i] for i in c_idx}
                        got = evaluate([core[i] for i in c_idx], preds)
                        fpr = float(got["token_level"]["fpr"] or 0.0)
                        key = (fpr <= 0.40, float(got["span_coverage"]["f1"]), cap or 0)
                        if best is None or key > best[0]:
                            best = (key, (q, cap))
                chosen[name] = best[1]
            result["chosen"].append(dict(scheme=scheme, fold=k, **chosen))
            for name in names:
                if name == "base":
                    preds = {core[i]["pair_id"]: base[i] for i in t_idx}
                else:
                    kept_t = veto(marked, probs, base, t_idx, t)
                    q, cap = chosen[name]
                    expanded = expand_rank(kept_t, t_idx, answer_of, q, cap)
                    preds = {core[i]["pair_id"]: expanded[i] for i in t_idx}
                got = evaluate([core[i] for i in t_idx], preds)
                result["schemes"][scheme][name]["folds"].append(
                    {lvl: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for lvl, v in got.items()})
                for lvl, v in got.items():
                    slot = acc[name].setdefault(lvl, dict(tp=0, fp=0, fn=0, tn=0))
                    for f in ("tp", "fp", "fn", "tn"):
                        slot[f] += v[f]
            print(scheme, "фолд", k, "выбрано:", chosen, flush=True)
        for name in names:
            result["schemes"][scheme][name]["sum"] = acc[name]
    (OUT / "result75.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
    print("записано", OUT / "result75.json")


if __name__ == "__main__":
    main()
