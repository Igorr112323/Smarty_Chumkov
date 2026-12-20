"""Optional local refinement for inclusive character intervals.

No corpus, labels or prediction confidences are read here. The answer-level
decision is immutable. The sentence detector is shared with fact38.
"""
from collections import Counter, defaultdict
import re

from .discourse38 import _ABSENT, _CONTEXT
from .fact38 import Bag, plain, segments, split_passages, trim

_LIST = re.compile(r"(?:\d+[.)]|[•*–—-])\s+")
_CUT = re.compile(r"[,;:](?=\s)|\s[—–]\s")
_MARK = re.compile(
    r"(?:но|зато|однако|хотя|впрочем|а|что|чтобы|котор\w*|прич[её]м|где|"
    r"следовательно|поэтому|при этом|в том числе|включая|таким образом|например)\b", re.I
)
_INSERT = re.compile(r"\([^()\n]+\)|\s[—–]\s[^—–\n]+\s[—–](?=\s|$)")
_CLAIM = re.compile(
    r"\b(?:вывод|предположить|предполагать|заключить|считать|полагать|допустить)"
    r"\s*,\s*(?=что\b)", re.I)
_COMMA = re.compile(r"[,;:](?=\s)")

# Selected by tools.polish_trial38 on the 150 development validation pairs.
POLICY = ("all", .50, "island")


def _normalize(answer, boxes):
    n = len(answer)
    result = []
    for left, right in sorted((int(i), int(j)) for i, j in boxes):
        if not 0 <= left <= right < n:
            raise ValueError("Interval outside answer")
        if result and left <= result[-1][1]:
            result[-1] = (result[-1][0], max(result[-1][1], right))
        else:
            result.append((left, right))
    return result


class Evidence:
    """Term, passage and adjacent pair coverage. Index lives for one answer."""

    def __init__(self, answer, document):
        self.answer = answer
        self.cache = {}
        self.index = defaultdict(list)
        self.pairs = set()
        for k, part in enumerate(split_passages(document)):
            doc = Bag(plain(part), self.cache)
            self.pairs.update(doc.pairs)
            for term in doc.short:
                self.index[term].append(k)
        self.scores = {}

    def measure(self, text):
        if text not in self.scores:
            if len(self.scores) >= 512:
                self.scores.clear()
            self.scores[text] = self._measure(text)
        return self.scores[text]

    def _measure(self, text):
        q = Bag(plain(_LIST.sub("", text, count=1)), self.cache)
        n = len(q.short)
        if n == 0:
            return .5, 0
        passages = Counter()
        covered = 0
        for term in q.short:
            matches = self.index.get(term)
            if matches:
                passages.update(matches)
                covered += 1
        local = max(passages.values(), default=0) / n
        order = len(q.pairs & self.pairs) / len(q.pairs) if q.pairs else local
        return (.40 * covered / n + .30 * local + .30 * order), n

    def focus(self, left, right, clip):
        """Prefer an isolated weak clause only if the rest is well supported."""
        text = self.answer[left:right+1]
        if clip == "off" or not 40 <= len(text) <= 1400:
            return left, right

        parts = list(segments(text))
        discourse = clip in ("discourse", "island")
        scores = [self.measure(text[a:b])[0] for a, b in parts] if clip == "island" else []

        # Separate an explicit deduction from the evidence or disclaimer
        # surrounding it. Keep multi-sentence deductions intact if ambiguous.
        if discourse and len(parts) > 1:
            deductions = []
            for start, stop in parts:
                cue = _CLAIM.search(text, start, stop)
                if cue and self.measure(text[cue.end():stop])[1] >= 3:
                    deductions.append((left + cue.end(), left + stop - 1))
            if len(deductions) == 1 and (not scores or max(scores) >= .5):
                return deductions[0]

        # Merging adjacent flags is harmful if one unsupported statement
        # stands out against every other, consistently well-supported one.
        if scores and len(parts) > 1:
            weak, other = sorted(range(len(scores)), key=scores.__getitem__)[:2]
            if (scores[weak] <= .4 and scores[other] >= .55
                    and scores[weak] + .25 <= scores[other]):
                start, stop = parts[weak]
                if self.measure(text[start:stop])[1] >= 3:
                    return left + start, left + stop - 1

        def candidates():
            for start, stop in parts:
                piece = text[start:stop]
                if clip != "syntax":
                    yield start, stop
                for ins in _INSERT.finditer(piece):
                    yield start + ins.start(), start + ins.end()
                cut = _COMMA if discourse else _CUT
                cuts = [start] + [start + m.end() for m in cut.finditer(piece)] + [stop]
                if len(cuts) < 3:
                    continue
                for a, b in zip(cuts, cuts[1:]):
                    # A strong discourse marker can introduce either an
                    # unsupported conclusion or evidence for the previous claim.
                    if (clip != "syntax" or _MARK.match(text[a:b].lstrip())
                            or _MARK.match(text[b:stop].lstrip())):
                        yield a, b

        best = 0.
        chosen = left, right
        for a, b in candidates():
            a, b = trim(text, a, b)
            if b - a < 12 or len(text) - (b - a) < 18:
                continue
            score, count = self.measure(text[a:b])
            if count < 3 or score > .45:
                continue
            kept, other = self.measure(text[:a] + " " + text[b:])
            margin = kept - score
            if other >= 4 and kept >= .6 and margin >= .35 and margin > best:
                chosen = left + a, left + b - 1
                best = margin
        return chosen


def apply(answer, boxes, evidence, policy):
    """Run one policy with the same pre-computed evidence for ablations."""
    merge, expand, clip = policy
    selected = _normalize(answer, boxes)
    if not selected or merge == "off" and not expand and clip == "off":
        return selected
    parts = [(a, b-1) for a, b in segments(answer)]
    at = {p: i for i, p in enumerate(parts)}
    if merge != "off" and all(p in at for p in selected):
        active = {at[p] for p in selected}

        def supported(i):
            a, b = parts[i]
            return evidence.measure(answer[a:b+1])[0]

        # When a list mixes copied and novel items, keep its boundaries.
        # A disclaimer alone should not extend an ungrounded factual claim.
        mixed = False
        single = len(selected) == 1
        if merge in ("context", "agreement", "running_count"):
            items = [supported(k) for k, (a, b) in enumerate(parts)
                     if _LIST.match(answer[a:b+1])]
            mixed = bool(items and min(items) <= .30 and max(items) >= .55)

        def adjacent(i, j):
            a, b = parts[i]
            c, d = parts[j]
            if answer[b+1:c].strip():
                return False
            if merge == "all":
                return True
            separate = _LIST.match(answer[c:d+1]) or answer[b] == ";"
            if merge == "prose":
                return not separate
            if merge == "context":
                return not (mixed and separate)
            if merge in ("agreement", "running_count"):
                # Two direct decisions are evidence for a run. A lone flag
                # should not pull in the rest of a mixed enumeration.
                # running_count is retired and only reproduces a development
                # run where the output length affected subsequent decisions.
                lone = single if merge == "agreement" else len(selected) == 1
                return not (mixed and separate and lone)
            return (not separate or max(supported(i), supported(j)) < .55)

        if expand:
            # Grow from a weak prediction only through neighbouring sentences
            # which independently have low local support.
            frontier = [i for i in active if supported(i) <= expand + .15]
            while frontier:
                i = frontier.pop()
                for j in (i-1, i+1):
                    if 0 <= j < len(parts) and j not in active:
                        a, b = parts[j]
                        piece = answer[a:b+1]
                        if (merge in ("context", "agreement", "running_count")
                                and _ABSENT.search(piece) and _CONTEXT.search(piece)):
                            continue
                        if supported(j) <= expand and adjacent(min(i,j), max(i,j)):
                            active.add(j)
                            frontier.append(j)

        selected = []
        for i in sorted(active):
            a, b = parts[i]
            if i-1 in active and adjacent(i-1, i):
                selected[-1] = selected[-1][0], b
            else:
                selected.append((a, b))
    return [evidence.focus(a, b, clip) for a, b in selected]


def refine(answer, document, boxes):
    """Convert detections to ordered, non-overlapping inclusive intervals."""
    original = _normalize(answer, boxes)
    if not original or len(answer) > 20000 or len(document) > 100000:
        return original
    return apply(answer, original, Evidence(answer, document), POLICY)
