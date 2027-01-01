"""Волна 76: новая базовая модель — обучаемый детектор на уровне клаузы (план work/w76/plan.md).

Кандидаты — клаузы ответа (чистая функция текста). Признаки и idf — только из A; модель обучается
внутри фолда на A, порог выбирается на C по зафиксированному правилу, применяется к T.
Никаких обращений к закрытой части; val не измеряется.
"""
import json
import math
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "w69"))
sys.path.insert(0, str(HERE.parent / "w71"))
import common69 as c
import runner71 as r71

OUT = c.ROOT / "research/rule53-452/outputs/wave76"
OUT.mkdir(parents=True, exist_ok=True)

TOKEN = re.compile(r"\S+")
NUMBERS = re.compile(r"\d+")
SENT_END = r71.SENT_END
SPLIT = re.compile(
    r"[,;:—–()]| - |\s(?:что|чтобы|но|а|или|поскольку|когда|если|которая|которые|которых|которым|"
    r"который|чем)\s|\sтак как\s|\sпри этом\s")
TAU = [round(0.30 + 0.05 * i, 2) for i in range(9)]
STEPS, LR, L2 = 500, 0.5, 1e-3
DIM = 16
UPPER = re.compile(r"\b[А-ЯЁA-Z][а-яёa-z\-]+")


def clauses(text):
    """Клаузы ответа: границы — разделители и связки, обрезка по пробелам, минимум 2 токена."""
    out = []
    for s, e in r71.sentences(text):
        piece = text[s:e + 1]
        cuts = [(s + m.start(), s + m.end()) for m in SPLIT.finditer(piece)]
        starts = [s]
        for bs, be in cuts:
            starts.append(be)
        bounds = []
        for i, st in enumerate(starts):
            en = cuts[i][0] if i < len(cuts) else e + 1
            if i < len(cuts) and cuts[i][0] < st:
                en = st
            bounds.append((st, en))
        for st, en in bounds:
            while st < en and text[st].isspace():
                st += 1
            while en - 1 >= st and text[en - 1].isspace():
                en -= 1
            if st < en and len(TOKEN.findall(text[st:en])) >= 2:
                out.append((st, en - 1))
    return out


class Marked(r71.Row):
    def __init__(self, row, base_spans, stem):
        super().__init__(row, base_spans, stem)
        self.clauses = clauses(self.answer)
        self.cl_tokens = []
        for s, e in self.clauses:
            idx = [i for i, tok in enumerate(self.tokens) if tok[1] >= s and tok[0] <= e]
            self.cl_tokens.append(idx)
        self.cl_stems = [sorted({self.tokens[i][2] for i in idx}) for idx in self.cl_tokens]
        self.cl_label = []
        for idx in self.cl_tokens:
            mask = self.gold_union()
            hit = sum(1 for i in idx if i in mask)
            self.cl_label.append(1.0 if idx and hit / len(idx) >= 0.5 else 0.0)

    def gold_mask(self):
        return self.gold_union()

    def base_risk(self, idx):
        """(доля токенов клаузы в спанах rule53, максимальный risk, начинается ли клауза в спане)."""
        cover, risk, starts = 0, 0.0, 0.0
        for k, i in enumerate(idx):
            tok = self.tokens[i]
            for span in self.base:
                if span["start"] <= tok[0] and tok[1] <= span["end"]:
                    cover += 1
                    risk = max(risk, float(span.get("risk", 0.0)))
                    if k == 0:
                        starts = 1.0
                    break
        return cover / len(idx), risk, starts


def idf_of(stem_, df, n):
    return math.log((1 + n) / (1 + df.get(stem_, 0))) + 1.0


def build_index(r):
    """Для каждой клаузы — индексы предложений документа, делящих хотя бы один стем (кэш по строке)."""
    inv = {}
    for j, sent in enumerate(r.doc_sents):
        for s in sent:
            inv.setdefault(s, set()).add(j)
    cands = []
    for stems in r.cl_stems:
        pool = set()
        for s in stems:
            pool |= inv.get(s, set())
        cands.append(sorted(pool))
    return inv, cands


def features(r, j, df, n, cands):
    idx = r.cl_tokens[j]
    stems = r.cl_stems[j]
    if not idx or not stems:
        return None
    toks = [r.tokens[i] for i in idx]
    total = max(1, len(r.tokens))
    weight = sum(idf_of(s, df, n) for s in stems)
    novel_share = sum(1 for s in stems if s not in r.doc_stem) / len(stems)
    best = 0.0
    for dj in cands[j]:
        doc_sent = r.doc_sents[dj]
        common = sum(idf_of(s, df, n) for s in stems if s in doc_sent)
        best = max(best, common / weight)
    mean_idf = weight / len(stems)
    text = r.answer[r.clauses[j][0]:r.clauses[j][1] + 1]
    numbers = NUMBERS.findall(text)
    num_novel = (sum(1 for x in numbers if x not in r.doc_nums) / len(numbers)) if numbers else 0.0
    q_share = len({s for s in stems if s in r.q_stem}) / len(stems)
    position = r.clauses[j][0] / max(1, len(r.answer) - 1)
    quotes = 1.0 if any(q in text for q in ('"', "«")) else 0.0
    best_run = run = 0
    for t in toks:
        run = run + 1 if t[2] in r.doc_stem else 0
        best_run = max(best_run, run)
    copy_run = best_run / len(toks)
    cover, risk, starts = r.base_risk(idx)
    digits = 1.0 if numbers else 0.0
    lead = MIN_LEAD
    upper = [w for w in UPPER.findall(text)]
    upper_unknown = (sum(1 for w in upper if lead(w) not in r.doc_stem and w != text.split()[0])
                     / len(upper)) if upper else 0.0
    return [len(toks) / total, novel_share, best, mean_idf, num_novel, q_share, position, quotes,
            copy_run, len(toks) / 30.0, cover, risk, starts, digits, upper_unknown,
            j / max(1, len(r.clauses) - 1)]


def key():
    import spanver.russian_stem as rs
    return rs.russian_stem


MIN_LEAD = None


def spans_from(r, probs, tau, extra):
    picked = [r.clauses[j] for j, p in enumerate(probs) if p is not None and p >= tau]
    picked += [(s["start"], s["end"]) for s in extra]
    picked.sort()
    merged = []
    for s, e in picked:
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    return [dict(start=s, end=e, risk=0.6, type="unsupported_addition", confidence=0.6)
            for s, e in merged]


def evaluate(rows, predictions):
    counter = c.collections.Counter()
    c.add_counts(counter, c.r39.metrics(rows, lambda pair: predictions[pair["pair_id"]]))
    return c.finish(counter)


def choose(rows_c, probs_c, tau):
    preds = {r.row["pair_id"]: spans_from(r, probs_c[r.row["pair_id"]], tau, []) for r in rows_c}
    return evaluate([r.row for r in rows_c], preds)


def pick_tau(rows_c, probs_c):
    scored = []
    for tau in TAU:
        got = choose(rows_c, probs_c, tau)
        fpr = float(got["token_level"]["fpr"] or 0.0)
        scored.append((tau, float(got["token_level"]["f1"]), fpr, float(got["span_coverage"]["f1"])))
    strict = [x for x in scored if x[2] <= 0.35 and x[3] >= 0.50]
    if strict:
        return max(strict, key=lambda x: (x[1], -x[2], x[0]))[0], scored, "strict"
    loose = [x for x in scored if x[2] <= 0.40]
    if loose:
        return max(loose, key=lambda x: (x[1], -x[2], x[0]))[0], scored, "loose"
    return max(scored, key=lambda x: (x[1], -x[2], x[0]))[0], scored, "fallback"


def main():
    global MIN_LEAD
    stem = __import__("spanver.russian_stem", fromlist=["russian_stem"]).russian_stem
    MIN_LEAD = stem
    r71.STEPS, r71.LR, r71.L2 = STEPS, LR, L2
    core = c.load_core()
    cache = json.loads((c.ROOT / "out/raw_cache.json").read_text(encoding="utf-8"))
    assert cache["train_sha"] == c.TRAIN_SHA and cache["package_sha"] == c.PACKAGE_SHA
    base = [c.r53.transform(cache["raws"][i], core[i]["model_output"], core[i]["document_text"])
            for i in range(len(core))]
    marked = [Marked(core[i], base[i], stem) for i in range(len(core))]
    indexes = [build_index(r) for r in marked]
    by_id = {r.row["pair_id"]: r for r in marked}
    schemes = c.schemes(core)

    result = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), wave="76",
                  provenance=dict(train_sha256=c.TRAIN_SHA, package_sha256=c.PACKAGE_SHA,
                                  plan="research/rule53-452/work/w76/plan.md"),
                  frozen=dict(tau_grid=TAU, steps=STEPS, lr=LR, l2=L2, dim=DIM,
                              split_pattern=SPLIT.pattern, variants=["L", "H"]),
                  schemes={}, chosen=[], stats=dict(clauses=sum(len(r.clauses) for r in marked),
                                                     positives=sum(int(sum(r.cl_label))
                                                                   for r in marked)))
    print("клауз:", result["stats"], "пар:", len(marked), flush=True)
    for scheme, folds in schemes.items():
        result["schemes"][scheme] = {name: dict(folds=[], sum=None) for name in ("base", "L", "H")}
        acc = {name: {} for name in ("base", "L", "H")}
        for k in range(5):
            a_idx, c_idx, t_idx = c.roles(folds, k)
            df, n_docs = r71.document_frequencies([core[i] for i in a_idx], stem)
            xs, ys = [], []
            for i in a_idx:
                r = marked[i]
                for j in range(len(r.clauses)):
                    x = features(r, j, df, n_docs, indexes[i][1])
                    if x is not None:
                        xs.append(x)
                        ys.append(r.cl_label[j])
            model = r71.train_model(xs, ys)

            def probs_for(idx_list):
                out = {}
                for i in idx_list:
                    r = marked[i]
                    out[r.row["pair_id"]] = [features(r, j, df, n_docs, indexes[i][1])
                                             for j in range(len(r.clauses))]
                    out[r.row["pair_id"]] = [
                        None if x is None else r71.predict_proba(model, x)
                        for x in out[r.row["pair_id"]]]
                return out

            probs_c = probs_for(c_idx)
            tau, scored, rule = pick_tau([marked[i] for i in c_idx], probs_c)
            chosen = dict(tau=tau, rule=rule, grid=scored)
            result["chosen"].append(dict(scheme=scheme, fold=k, **chosen))
            print(scheme, "фолд", k, "tau", tau, rule, flush=True)

            probs_t = probs_for(t_idx)
            for name in ("base", "L", "H"):
                preds = {}
                for i in t_idx:
                    r = marked[i]
                    if name == "base":
                        spans = base[i]
                    elif name == "L":
                        spans = spans_from(r, probs_t[r.row["pair_id"]], tau, [])
                    else:
                        spans = spans_from(r, probs_t[r.row["pair_id"]], tau, base[i])
                    preds[r.row["pair_id"]] = spans
                got = evaluate([core[i] for i in t_idx], preds)
                result["schemes"][scheme][name]["folds"].append(
                    {lvl: dict(tp=v["tp"], fp=v["fp"], fn=v["fn"], tn=v["tn"])
                     for lvl, v in got.items()})
                for lvl, v in got.items():
                    slot = acc[name].setdefault(lvl, dict(tp=0, fp=0, fn=0, tn=0))
                    for f in ("tp", "fp", "fn", "tn"):
                        slot[f] += v[f]
        for name in ("base", "L", "H"):
            result["schemes"][scheme][name]["sum"] = acc[name]
    (OUT / "result76.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8")
    print("записано", OUT / "result76.json")


if __name__ == "__main__":
    main()
