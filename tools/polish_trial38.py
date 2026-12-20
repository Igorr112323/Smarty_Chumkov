"""Validate boundary-only rules on val; lock one before running development folds.

Run from repository root with python -m tools.polish_trial38 --confirm
after the val-only run, with POLICY in spanver.polish38 set to the winner.
"""
import argparse
from itertools import product
from pathlib import Path

import numpy as np

from spanver import evaluate
from spanver.grounds38 import activate
from spanver.polish38 import POLICY, Evidence, apply, refine
from tools.blend38 import get_groups
from tools.scoreboard38 import REPORT, CounterRow, as_spans, concise, export, report, sha, totals

TARGET = REPORT / "polish-study.json"
MODES = ("auto", "local")
POLICIES = [(m, x, c) for m, x, c in product(
    ["off", "all", "prose", "weak"], [0., .35, .50], ["off", "syntax", "coverage"]
) if m != "off" or not x]
POLICIES += [(m, x, c) for m, x, c in product(
    ["all", "context"], [0., .35, .50, .65], ["off", "coverage", "discourse"]
) if (m, x, c) not in POLICIES]
POLICIES += [(m, x, c) for m, x, c in product(
    ["all", "context", "running_count", "agreement"], [0., .35, .50, .65], ["coverage", "island"]
) if (m, x, c) not in POLICIES]


def reference(mat, signals, mode):
    return activate(mat, signals, "hybrid", mode, .5)


def compare(rows, old, new):
    gained = lost = revised = saved = added = 0
    for r, first, second in zip(rows, old, new, strict=True):
        if bool(first) != bool(second):
            raise ValueError("Changed answer")
        if any(i[1] >= j[0] for i, j in zip(second, second[1:])):
            raise ValueError("Overlapping or unsorted intervals")
        if first == second:
            continue
        revised += 1
        _, before, _ = evaluate.match_spans(as_spans(first), r["spans"])
        _, after, _ = evaluate.match_spans(as_spans(second), r["spans"])
        gained += len(after - before)
        lost += len(before - after)
        change = len(first) - len(before) - len(second) + len(after)
        saved += max(change, 0)
        added += max(-change, 0)
    return dict(answers_changed=0, revised_boundaries=revised,
                tp_recovered=gained, tp_lost=lost, net_tp=gained-lost,
                fp_removed=saved, fp_added=added, net_fp=added-saved)


def merit(result):
    return (result["span"]["f1"] + .35 * result["token"]["f1"]
            - 2. * sum(max(0., result[level]["fpr"] - .35)
                       for level in ["token", "answer", "candidate"]))


def select(validation):
    rows, mat, signals, halves = validation
    baseline = {k: reference(mat, signals, k) for k in MODES}
    evidence = [Evidence(r["model_output"], r["document_text"]) if any(v[i] for v in baseline.values())
                else None for i, r in enumerate(rows)]
    counters = [CounterRow(r) for r in rows]
    results = []
    for number, variant in enumerate(POLICIES):
        record = dict(policy=list(variant), iteration=1+(number>=30)+(number>=48)+(number>=64),
                      eligible=variant[0] != "running_count")
        half_scores = []
        pooled = []
        for method in MODES:
            old = baseline[method]
            changed = [apply(r["model_output"], b, e, variant)
                       for r, b, e in zip(rows, old, evidence, strict=True)]
            total = report(rows, changed, domains=False)["total"]
            raw = np.asarray([c.counts(b) for c, b in zip(counters, changed, strict=True)])
            split = [totals(raw[ix].sum(0)) for ix in halves]
            record[method] = dict(total=total, by_half=split, diff=compare(rows, old, changed))
            half_scores.extend(map(merit, split))
            pooled.append(merit(total))
        record["score"] = (.5 * sum(pooled)/len(pooled) + .25 * min(pooled)
                           + .25 * min(half_scores))
        results.append(record)
        print("val", variant, round(record["score"], 5),
              *(concise(record[k]["total"]) for k in MODES), flush=True)
    winner = max((v for v in results if v["eligible"]), key=lambda v: v["score"])
    print("selected", winner["policy"], flush=True)
    return results, winner


def check(group, folds=None):
    rows, mat, signals, _ = group
    output = {}
    for mode in MODES:
        old = reference(mat, signals, mode)
        new = [refine(r["model_output"], r["document_text"], b)
               for r, b in zip(rows, old, strict=True)]
        before = report(rows, old, f=folds, domains=False)
        after = report(rows, new, f=folds, domains=False)
        diff = compare(rows, old, new)
        for field in ["tp", "fp"]:
            assert diff["net_"+field] == (after["total"]["span"][field]
                                          - before["total"]["span"][field])
        assert before["total"]["answer"] == after["total"]["answer"]
        output[mode] = dict(before=before, after=after, diff=diff)
        print(len(rows), mode, concise(before["total"]), "->", concise(after["total"]), diff)
    return output


def invariants():
    assert refine("", "", []) == []
    assert refine("Слово.", "", [(2, 4), (0, 3), (0, 3)]) == [(0, 4)]
    example = "Одна запись. Другая запись."
    assert refine(example, "", [(13, 26), (0, 11)]) == [(0, 26)]
    assert refine(example, "x" * 100001, [(0, 11)]) == [(0, 11)]
    try:
        refine("a", "", [(0, 1)])
    except ValueError:
        pass
    else:
        raise AssertionError("Out-of-bounds interval accepted")


def main(confirm):
    invariants()
    groups, folds = get_groups("top-224n", ["authored"], [], True, False)
    validation, winner = select(groups["val"])
    if not confirm:
        return
    assert winner["policy"] == list(POLICY), "Set POLICY from validation before confirmation"
    assert len(POLICIES) == 72 and len(set(POLICIES)) == 72
    sources = ("spanver/polish38.py", "tools/polish_trial38.py", "spanver/fact38.py",
               "spanver/grounds38.py", "tools/scoreboard38.py", "tools/blend38.py",
               "spanver/discourse38.py")
    selection = dict(
        config=dict(view="top-224n", kind="hybrid", cut=.5, modes=MODES,
                    policy_fields=["join", "expand", "focus"], policy=POLICY),
        sha256={k: sha(Path(k).read_bytes()) for k in sources},
        validation=validation,
        protocol=[
            "Development only. All parameters selected on val (150), using its two document-disjoint halves.",
            "Utility = SpanF1 + 0.35*TokenF1 - 2*sum(max(0,FPR-0.35)) across three FPRs.",
            "Score = 0.50*mean pooled utility + 0.25*min pooled utility + 0.25*min of 4 mode/half utilities.",
            "Ties use first in declared grid. The chosen policy is identical for both reference modes.",
            "Iteration 1: adjacency, list and lexical-support baseline (30).",
            "Iteration 2: discourse cue, mixed list and disclaimer variants (18).",
            "Iteration 3: sentence outlier variant, including 8 discarded running_count policies (16).",
            "running_count used mutable output length instead of original prediction count; excluded.",
            "Iteration 4: agreement uses original prediction count (8).",
            "551 rows: single locked-policy check pooled and by five document-disjoint folds.",
            "Authored: extra development stress check only, not used for selection.",
            "TP recovered/lost use gold index differences under greedy 1:1 inclusive IoU >= 0.5 matching.",
            "FP removed/added sum per-row reductions/increases; a moved unmatched FP is not counted twice.",
            "Every pooled result checked against spanver.evaluate.metrics. Span TN undefined.",
            "F1=2TP/(2TP+FP+FN). FPR=FP/(FP+TN); span FPR uses fixed candidates.",
        ],
    )
    validation_result = check(groups["val"])
    for mode in MODES:
        assert validation_result[mode]["after"]["total"] == winner[mode]["total"]
    digest = export(TARGET, selection)
    print("locked", digest, flush=True)
    confirm_result = check(groups["train"], folds)
    stress = check(groups["authored"])
    output = dict(selection=selection, locked_sha256=digest, val=validation_result,
                  development_551=confirm_result, authored=stress)
    export(TARGET, output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm", action="store_true")
    main(**vars(parser.parse_args()))
