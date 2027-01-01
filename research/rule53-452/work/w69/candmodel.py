"""Wave 69b frozen components: candidate universe, local-alignment support features, ranker.

Everything here is label-blind; gold is used only to fit the ranker inside a fold.
"""
import math
import re

from spanver.module import TOKEN_RE, stem, normalize, NEGATION_WORDS, UNCERTAINTY_WORDS, marker_offsets
from spanver.protocol_candidates import candidate_spans

SENTENCE_RE = re.compile(r"[^.!?\n]+[.!?]*")
NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)?")
CAP_RE = re.compile(r"^[A-ZА-ЯЁ]")
STOP = frozenset("""и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только
ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был него до
вас нибудь опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней для мы тебя их чем
была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой совсем ним
здесь этом один почти мой тем чтобы нее сейчас были куда зачем всех никогда можно при наконец два об
другой хоть после над больше тот через эти нас про всего них какая много разве три эту моя впрочем хорошо
свою этой перед иногда лучше чуть том нельзя такой им более всегда конечно всю между это также который
которая которые котором согласно данный данная данные является составлять составил составляет млн тыс руб
год году года лет месяцев месяц день дней""".split())


def trigrams(w):
    return {w[i:i + 3] for i in range(max(1, len(w) - 2))}


class Doc:
    def __init__(self, text):
        toks = [(normalize(m.group(0)), m.start()) for m in TOKEN_RE.finditer(text or "")]
        self.tokens = [t for t, _ in toks]
        self.low = [t.lower() for t in self.tokens]
        self.stems = [stem(t) for t in self.low]
        self.stem_set = set(self.stems)
        self.positions = {}
        for i, s in enumerate(self.stems):
            self.positions.setdefault(s, []).append(i)
        self.prefix = {}
        for s in set(self.low):
            self.prefix.setdefault(s[:4], set()).add(s)
        self.grams = {s: trigrams(s) for s in set(self.low)}
        self.numbers_at = {}
        for i, t in enumerate(self.tokens):
            for m in NUMBER_RE.finditer(t):
                self.numbers_at.setdefault(i, []).append(m.group(0).replace(",", "."))
        self.numbers = {n for v in self.numbers_at.values() for n in v}

    def fuzzy(self, word):
        g = trigrams(word)
        best = 0.0
        for other in self.prefix.get(word[:4], ()):
            og = self.grams[other]
            if not og:
                continue
            inter = len(g & og)
            if inter:
                best = max(best, inter / len(g | og))
        return best


def answer_tokens(answer):
    out = []
    for m in TOKEN_RE.finditer(answer):
        raw = m.group(0)
        low = normalize(raw).lower()
        out.append({"raw": raw, "low": low, "stem": stem(low), "start": m.start(),
                    "end": m.end() - 1, "numbers": [n.replace(",", ".") for n in NUMBER_RE.findall(raw)]})
    return out


def markers(answer, words, pad):
    return marker_offsets(answer, words)


def align(answer_toks, doc):
    """Best single-offset doc alignment for the answer; returns per-token local support."""
    votes = {}
    for i, t in enumerate(answer_toks):
        if t["low"] in STOP or len(t["low"]) < 3:
            continue
        for p in doc.positions.get(t["stem"], ())[:80]:
            k = p - i
            votes[k] = votes.get(k, 0) + 1
    offset = max(votes.items(), key=lambda kv: (kv[1], -abs(kv[0])))[0] if votes else 0
    out = []
    for i, t in enumerate(answer_toks):
        j = i + offset
        inside = 0 <= j < len(doc.stems)
        exact = 1.0 if (inside and doc.stems[j] == t["stem"]) else 0.0
        near = 0.0
        if not exact and inside:
            lo, hi = max(0, j - 2), min(len(doc.low), j + 3)
            near = 1.0 if any(doc.stems[k] == t["stem"] for k in range(lo, hi)) else 0.0
        fuzzy = 0.0 if exact else doc.fuzzy(t["low"])
        out.append({"win_exact": exact, "win_near": near, "win_fuzzy": fuzzy,
                    "win_number": 1.0 if (inside and set(t["numbers"]) & set(doc.numbers_at.get(j, []))) else 0.0,
                    "doc_neg": 1.0 if (inside and any(w in doc.low[max(0, j - 3):j + 4] for w in ("не", "нет", "никогда"))) else 0.0})
    return out, offset


def pair_block(pair, extra=()):
    """Candidates + frozen feature matrix for one pair. `extra` spans are appended, not merged."""
    answer = pair["model_output"] or ""
    doc = Doc(pair["document_text"])
    toks = answer_tokens(answer)
    al, offset = align(toks, doc)
    neg = markers(answer, NEGATION_WORDS, 12)
    unc = markers(answer, UNCERTAINTY_WORDS, 25)
    rows = []
    for t, a in zip(toks, al):
        stemmed = t["stem"] in doc.stem_set
        fuzzy = 0.0 if stemmed else doc.fuzzy(t["low"])
        cap = bool(CAP_RE.match(t["raw"])) and t["start"] > 0
        rows.append({"t": t, "global": 1.0 if stemmed else fuzzy,
                     "win": max(a["win_exact"], a["win_near"], a["win_fuzzy"]),
                     "win_exact": a["win_exact"], "win_number": a["win_number"],
                     "doc_neg": a["doc_neg"],
                     "content": 0.0 if t["low"] in STOP else 1.0,
                     "number": bool(t["numbers"]),
                     "number_missing": bool(t["numbers"]) and not (set(t["numbers"]) & doc.numbers),
                     "entity": cap, "entity_missing": bool(cap) and not stemmed,
                     "neg": any(l - 12 <= t["start"] <= r + 12 for l, r in neg),
                     "unc": any(l - 25 <= t["start"] <= r + 25 for l, r in unc)})
    n = len(rows) or 1
    cont = [r for r in rows if r["content"] > 0]
    ans_global = sum(r["global"] for r in cont) / max(len(cont), 1)
    ans_win = sum(r["win"] for r in cont) / max(len(cont), 1)
    ans_num_missing = sum(r["number_missing"] for r in rows if r["number"]) / max(sum(1 for r in rows if r["number"]), 1)
    ans_ent_missing = sum(r["entity_missing"] for r in rows if r["entity"]) / max(sum(1 for r in rows if r["entity"]), 1)
    ans_neg = 1.0 if any(r["neg"] for r in rows) else 0.0
    ans_doc_neg = 1.0 if any(r["doc_neg"] for r in rows) else 0.0
    ss = sentences(answer)
    base = candidate_set(answer)
    cands = list(base)
    for e in extra:
        if e not in base:
            cands.append(e)
    feats, meta = [], []
    base_count = len(base)
    for a, b in cands:
        inside = [(r) for r in rows if r["t"]["start"] >= a and r["t"]["end"] <= b]
        if not inside:
            continue
        m = len(inside)
        cin = [r for r in inside if r["content"] > 0] or inside
        novel_run, run, run_chars = 0.0, 0, 0
        for r in inside:
            if r["content"] > 0 and r["global"] < 0.5:
                run += 1
                run_chars += r["t"]["end"] - r["t"]["start"] + 1
                novel_run = max(novel_run, run_chars)
            elif r["content"] > 0:
                run, run_chars = 0, 0
        nums = [r for r in inside if r["number"]]
        ents = [r for r in inside if r["entity"]]
        n_sent = sum(1 for x, y in ss if x <= a and b <= y)
        feats.append([
            1.0,
            (b - a + 1) / max(len(answer), 1),
            1.0 if (a == 0 and b == len(answer) - 1) else 0.0,
            n_sent,
            a / max(len(answer), 1),
            1.0 - sum(r["global"] for r in cin) / len(cin),
            1.0 - sum(r["win"] for r in cin) / len(cin),
            sum(r["win_exact"] for r in cin) / len(cin),
            (sum(r["number_missing"] for r in nums) / len(nums)) if nums else 0.0,
            1.0 if nums and doc.numbers else 0.0,
            (sum(r["entity_missing"] for r in ents) / len(ents)) if ents else 0.0,
            1.0 if any(r["neg"] for r in inside) else 0.0,
            1.0 if any(r["unc"] for r in inside) else 0.0,
            ans_global, ans_win, ans_num_missing, ans_ent_missing,
            ans_neg * (1.0 - ans_doc_neg), math.log1p(novel_run),
            len(cin) / m, math.log1p(len(inside)), math.log1p(len(doc.tokens)),
            1.0 if b >= len(answer) - 2 else 0.0,
        ])
        meta.append((a, b))
    return answer, meta, feats, rows, base_count


CAND_COLUMNS = (
    "bias", "len_frac", "is_whole", "n_sent", "start_frac", "novel_global", "novel_window",
    "win_exact", "number_missing", "numbers_both", "entity_missing", "negation", "uncertainty",
    "answer_novel_global", "answer_novel_window", "answer_number_missing", "answer_entity_missing",
    "neg_mismatch", "log_novel_run", "content_frac", "log_cand_tokens", "log_doc_tokens",
    "touches_end",
)


def sentences(text):
    out = []
    for m in SENTENCE_RE.finditer(text):
        g = m.group(0)
        lead = len(g) - len(g.lstrip())
        trail = len(g) - len(g.rstrip())
        if g.strip():
            out.append((m.start() + lead, m.end() - 1 - trail))
    return out


def candidate_set(answer):
    cands = {(s, e) for s, e, _ in candidate_spans(answer)}
    if answer:
        cands.add((0, len(answer) - 1))
    ss = sentences(answer)
    for i in range(len(ss)):
        for j in range(i, min(len(ss), i + 3)):
            cands.add((ss[i][0], ss[j][1]))
    return sorted((a, b) for a, b in cands if b >= a)


def candidate_label(pair, a, b):
    """1.0 if the candidate covers at least half of some gold span (aligned reading D1)."""
    for g in pair["spans"]:
        inter = max(0, min(g["end"], b) - max(g["start"], a) + 1)
        if 2 * inter >= (g["end"] - g["start"] + 1):
            return 1.0
    return 0.0
