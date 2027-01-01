"""Волна 73: бюджетное расширение по рангу риска (B1) и с ограничением длины флага (B2)."""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w69"))
import common69 as c

OUT = c.ROOT / "research/rule53-452/outputs/wave74"
OUT.mkdir(parents=True, exist_ok=True)
TOKEN = re.compile(r"\S+")
Q_GRID = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30]
M_GRID = [0.20, 0.25, 0.30, 0.35]
CAP_GRID = [10, 20, 30, 50]


def flagged_tokens(spans, answer):
    return sum(1 for m in TOKEN.finditer(answer)
               if any(s["start"] <= m.start() and m.end() - 1 <= s["end"] for s in spans))


def whole(answer, ref):
    return [dict(start=0, end=len(answer) - 1, risk=ref.get("risk", 0.6),
                 type=ref.get("type", "unsupported_addition"),
                 confidence=ref.get("confidence", 0.6))]


def apply_rank(rows, base, answer_of, q, cap=None):
    """Расширяет top-q пар по максимальному risk (в пределах переданного набора строк)."""
    scored = []
    for i in rows:
        spans = base[i]
        risk = max([s.get("risk", 0.0) for s in spans] or [0.0])
        scored.append((risk, i))
    scored.sort(reverse=True)
    take = int(round(q * len(rows)))
    chosen = set()
    for risk, i in scored[:take]:
        if not base[i]:
            continue
        if cap is not None and flagged_tokens(base[i], answer_of[i]) > cap:
            continue
        chosen.add(i)
    out = {}
    for i in rows:
        if i in chosen:
            ref = max(base[i], key=lambda s: s.get("risk", 0.0))
            out[i] = whole(answer_of[i], ref)
        else:
            out[i] = base[i]
    return out


def evaluate(rows, predictions):
    counter = c.collections.Counter()
    c.add_counts(counter, c.r39.metrics(rows, lambda pair: predictions[pair["pair_id"]]))
    return c.finish(counter)


def main():
    core = c.load_core()
    cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert cache["train_sha"] == c.TRAIN_SHA and cache["package_sha"] == c.PACKAGE_SHA
    base = [c.r53.transform(cache["raws"][i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    answer_of = [row["model_output"] for row in core]
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="74",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w74/plan.md"),
                  frozen=dict(q_grid=Q_GRID, cap_grid=CAP_GRID, margin_grid=M_GRID),
                  schemes={}, chosen=[])
    for scheme, folds in schemes.items():
        names = ("base", "M1", "M2")
        result["schemes"][scheme] = {name: dict(folds=[], sum=None) for name in names}
        acc = {name: {} for name in names}
        for k in range(5):
            _, c_idx, t_idx = c.roles(folds, k)
            chosen = {}
            for name in ("M1", "M2"):
                best = None
                for margin in M_GRID:
                    for q in Q_GRID:
                        caps = [None] if name == "M1" else CAP_GRID
                        for cap in caps:
                            preds_by_index = apply_rank(c_idx, base, answer_of, q, cap)
                            preds = {core[i]["pair_id"]: preds_by_index[i] for i in c_idx}
                            got = evaluate([core[i] for i in c_idx], preds)
                            fpr = float(got["token_level"]["fpr"] or 0.0)
                            key = (fpr <= margin, float(got["token_level"]["f1"]), -q, cap or 0, -margin)
                            if best is None or key > best[0]:
                                best = (key, (q, cap, margin))
                chosen[name] = best[1]
            result["chosen"].append(dict(scheme=scheme, fold=k, base=None, **chosen))
            for name in names:
                preds = {core[i]["pair_id"]: base[i] for i in t_idx}
                if name in chosen:
                    q, cap, _margin = chosen[name]
                    by_index = apply_rank(t_idx, base, answer_of, q, cap)
                    preds = {core[i]["pair_id"]: by_index[i] for i in t_idx}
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
    (OUT / "result74.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
    print("записано", OUT / "result74.json")


if __name__ == "__main__":
    main()
