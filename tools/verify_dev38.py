"""Audit published development arithmetic with the Python standard library only.

Run python -I -B tools/verify_dev38.py --write to refresh the snapshot.
Omit --write to verify it byte for byte. No recursive file discovery.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "docs/reports/release38"
OUTPUT = REPORT / "dev-audit.json"
PATTERNS = ("study-*.json", "probe-study-*.json", "pool-*.json", "geometry-*.json", "independent-*.json",
            "stable-*.json", "anchors-*.json", "*-study.json", "natural-*.json",
            "prose-*.json", "read-*.json", "statements-*.json", "mixed-*.json",
            "council-*.json", "scope-*.json", "effect-*.json", "stage-*.json", "course-*.json", "jury-*.json", "fusion-*.json", "signals-*.json", "window-*.json")
LEVELS = ("span", "token", "answer", "candidate")
COUNTS = ("tp", "fp", "fn", "tn")
# Fixed counts from the development reports, independent of prediction thresholds.
# Format: span positives followed by positives and negatives for each finite universe.
POPULATION = {551: (213, 7498, 13338, 195, 356, 412, 5342),
              150: (49, 1519, 3445, 46, 104, 85, 1289)}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(test, context):
    if not test:
        raise ValueError(context)


def unique(items):
    obj = dict(items)
    check(len(items) == len(obj), "duplicate JSON key")
    return obj


def ratio(num, den):
    return num / den if den else 0.0


def equal_rates(values, expected, path):
    for field, value in expected.items():
        actual = values[field]
        if value is None:
            check(actual is None, path + "/" + field)
        else:
            check(type(actual) in (float, int) and value == actual, path + "/" + field)


def totals(raw, path):
    """17 integers, span TN represented by 0 only in this compact encoding."""
    check(len(raw) == 17 and all(type(v) is int and v >= 0 for v in raw), path + "/nonnegative")
    s, t, a, c = (raw[i:i+4] for i in range(0, 16, 4))
    check(s[3] == 0, path + "/span_tn")
    check(s[0]+s[1] == c[0]+c[1]+raw[-1], path + "/predicted_spans")
    check(s[1] >= a[1] and s[2] >= a[2], path + "/answer_errors")
    check(s[0]+s[1] >= a[0]+a[1] and s[0]+s[2] >= a[0]+a[2], path + "/answers")
    # Class populations must stay constant when the threshold alone changes.
    return (s[0]+s[2], t[0]+t[2], t[1]+t[3], a[0]+a[2], a[1]+a[3], c[0]+c[2], c[1]+c[3])


def raw_vector(tab):
    return [0 if k == "span" and f == "tn" else tab[k][f]
            for k in LEVELS for f in COUNTS] + [tab["outside"]]


def table(tab, path, stats):
    n = tab["n"]
    check(type(n) is int and n >= 0, path + "/n")
    for label in LEVELS:
        cell = tab[label]
        tp, fp, fn, tn = (cell[k] for k in COUNTS)
        check((tn is None) == (label == "span"), path + "/" + label + "/tn")
        expected = dict(precision=ratio(tp, tp+fp), recall=ratio(tp, tp+fn),
                        f1=ratio(2*tp, 2*tp+fp+fn), fpr=None if tn is None else ratio(fp, fp+tn))
        equal_rates(cell, expected, path + "/" + label)
    vec = raw_vector(tab)
    pop = totals(vec, path)
    check(n == sum(vec[8:12]), path + "/answer_count")
    if n in POPULATION:
        check(pop == POPULATION[n], path + "/development_population")
        stats["population_checks"] += 1
    stats["tables"] += 1


def partition(obj, key, path, stats):
    parts = obj[key]
    rows = list(parts.values()) if isinstance(parts, dict) else parts
    sizes = sorted(r["n"] for r in rows)
    if key == "folds":
        if "/leave_source_out/" in path or path.startswith("/transfer/results/"):
            check(sizes == [2, 221, 328], path + "/source_sizes")
            key = "source_sums"
        else:
            check(sizes == [110]*4+[111], path + "/document_sizes")
            key = "five_fold_sums"
    elif key == "by_half":
        check(sizes == [75, 75], path + "/halves")
        key = "half_sums"
    else:
        key = "domain_sums"
    check(rows and sum(sizes) == obj["total"]["n"], path + "/" + key + "/n")
    summed = [sum(col) for col in zip(*(raw_vector(row) for row in rows), strict=True)]
    check(summed == raw_vector(obj["total"]), path + "/" + key)
    stats[key] += 1


def retrieval(obj, path, stats):
    # These observables measure passage retrieval, not classification quality.
    n = obj["top"]["n"]
    for method in ("top", "bridge", "linked"):
        data = obj[method]
        check(n == data["n"], path + "/n")
        if n:
            hit, first = data["hits"], data["first"]
            check(hit+data["misses"] == n and 0 <= hit <= data["uncut_hits"] <= n
                  and 0 <= first <= n, path + "/retrieval")
            equal_rates(data, dict(rate=hit/n, first_rate=first/n), path + "/" + method)
    pairs = obj["paired"]
    both = pairs.get("both", 0)
    check(sum(pairs.values()) == n and both+pairs.get("new_only", 0) == obj["linked"].get("hits", 0)
          and both+pairs.get("bridge_only", 0) == obj["bridge"].get("hits", 0), path + "/paired")
    stats["retrieval_groups"] += 1


def visit(obj, path, stats):
    if isinstance(obj, dict):
        if all(k in obj for k in LEVELS) and "n" in obj:
            table(obj, path, stats)
            return
        if all(k in obj for k in COUNTS):
            raise ValueError(path + "/unexpected confusion schema")
        if all(k in obj for k in ("top", "bridge", "linked", "paired")):
            retrieval(obj, path, stats)
            return
        if "total" in obj:
            for key in ("folds", "domains", "by_half"):
                if key in obj:
                    partition(obj, key, path, stats)
        for k, child in obj.items():
            visit(child, path + "/" + k, stats)
    elif isinstance(obj, list):
        for i, child in enumerate(obj):
            if isinstance(child, (dict, list)):
                visit(child, path + "/" + str(i), stats)


def discourse(obj, stats):
    for arm, entry in obj["arms"].items():
        cal = entry["calibration"]
        curve = cal["counts"]
        check(len(curve) == len(cal["thresholds"]), arm + "/thresholds")
        check(len({totals(row, arm) for row in curve}) == 1, arm + "/population")
        check(curve[cal["chosen"]] == raw_vector(entry["validation"]["total"]), arm + "/chosen")
        stats["compact_rows"] += len(curve)
        stats["chosen_rows"] += 1


def separate(sel, stats):
    check(sel["axes"] == ["half", "gate", "policy", "threshold", "counter"], "axes")
    gates, policies, grid = sel["gates"], sel["policies"], sel["grid"]
    for src, halves in sel["validation_curves"].items():
        check(len(halves) == 2, src + "/halves")
        for size, half in zip(sel["sources"][src], halves, strict=True):
            population = set()
            for gate, group in zip(gates, half, strict=True):
                for policy, curve in zip(policies, group, strict=True):
                    check(len(curve) == len(grid), src + "/thresholds")
                    for row in curve:
                        population.add(totals(row, gate + "/" + policy))
                        check(sum(row[8:12]) == size, src + "/half_size")
                    stats["compact_rows"] += len(curve)
            check(len(population) == 1, src + "/population")
        for key, trial in sel["trials"].items():
            gate, policy = key.split("/")
            i, j = gates.index(gate), policies.index(policy)
            first, second = (grid.index(trial["cuts"][k]) for k in ("C", "T"))
            cross = [a+b for a, b in zip(halves[0][i][j][first], halves[1][i][j][second], strict=True)]
            check(cross == trial["cross"][src], src + "/" + key + "/cross")
            stats["cross_sums"] += 1


def selected(obj, sel, stats):
    """Compare development totals to the separately committed selection tables."""
    if "profiles" in obj:
        for name, modes in obj["profiles"].items():
            for mode, tables in modes.items():
                choice = sel["choices"][name + "/" + mode + "/5"]
                for src, data in tables.items():
                    if src == "train" or (src == "val" and mode != "M"):
                        continue
                    reference = choice["validation" if src == "val" else src]
                    check(reference == data["total"], name + "/" + mode + "/" + src + "/selection")
                    stats["selected_totals"] += 1
        return
    estimates = obj["results"] if "results" in obj else obj["report"]
    if "options" in sel and "response_grid" in sel:
        check(set(estimates) == set(sel["selected"].values()), "incomplete mixed selection")
        check(sel["selected"] == obj["selected"], "changed selected profiles")
        for name, entry in estimates.items():
            for src, table_data in sel["options"][name]["calibration"].items():
                check(table_data == entry[src]["M"]["total"], name + "/" + src + "/calibration")
                stats["selected_totals"] += 1
        return
    if "selection" in sel and "pick" in sel:
        check(set(estimates) == set(sel["selection"]), "incomplete signal selection")
        for name, entry in sel["selection"].items():
            decision = entry["trials"][entry["winner"]]
            check(decision["merged"] == estimates[name]["val"]["M"]["total"], name + "/val/selected")
            stats["selected_totals"] += 1
        return
    if "raw_halves" in sel:
        curves=sel["raw_halves"]
        check(len(curves)==len(sel["options"]), "invalid scope grid")
        for option in curves:
            for k, halves in option.items():
                check(len(halves)==2 and all(len(h)==len(sel["thresholds"]) for h in halves), "scope shape")
                for h in halves:
                    for v in h:
                        check(len(v)==17 and v[3]==0 and all(type(i) is int and i>=0 for i in v), "scope vector")
                        pop=totals(v,"scope/"+k)
                        if k=="val":check(sum(v[8:12])==75,"scope val count")
                        stats["scope_rows"]+=1
        for key, info in sel["arms"].items():
            p=info["settings"]["M"]
            j=sel["options"].index({k:p[k]for k in ("scope","kind")})
            t=sel["thresholds"].index(p["threshold"])
            for corpus,arr in curves[j].items():
                q=[a+b for a,b in zip(arr[0][t],arr[1][t],strict=True)]
                check(q==raw_vector(info["counts"][corpus]["M"]),"scope mismatch")
    specs = sel["arms"] if "arms" in sel else (sel["policies"] if isinstance(sel.get("policies"), dict) else sel["selected"])
    check(set(specs) == set(estimates), "different arms in selection and result")
    for name, entry in specs.items():
        sources = entry["selection"] if "selection" in entry else entry["counts"]
        for src, data in sources.items():
            if "policies" in sel and src not in estimates[name]:
                check(name not in obj["chosen"].values() and src not in ("val","train"), "missing winner")
                stats["only_in_calibration"] += 1
                continue
            check(data["M"] == estimates[name][src]["M"]["total"], name + "/" + src + "/selection")
            stats["selected_totals"] += 1


def report():
    check(REPORT.resolve() == REPORT and not REPORT.is_symlink(), "report folder")
    paths = sorted({p for pat in PATTERNS for p in REPORT.glob(pat)})
    check(paths, "no matching development reports")
    files, overall, paired = {}, Counter(), {}
    for p in paths:
        check(p.parent == REPORT and not p.is_symlink() and p.is_file() and p.resolve() == p, p.name)
        data = p.read_bytes()
        counts = Counter()
        record = files[p.name] = dict(sha256=sha(data), checks=counts)
        try:
            obj = json.loads(data, object_pairs_hook=unique)
            visit(obj, "", counts)
            if p.name == "discourse-study.json":
                discourse(obj, counts)
            if p.name == "separate-study.json":
                sel = obj["selection"]
                separate(sel, counts)
                digest = sha(json.dumps(sel, sort_keys=True, separators=(",", ":")).encode())
                check(digest == obj["selection_sha256"], "selection SHA")
                counts["selection_links"] += 1
            if p.name == "polish-study.json":
                digest = sha((json.dumps(obj["selection"], sort_keys=True, indent=1)+"\n").encode())
                check(digest == obj["locked_sha256"], "selection SHA")
                counts["selection_links"] += 1
            if p.name.startswith(("pool-", "geometry-", "stable-", "anchors-", "signals-", "mixed-", "read-", "statements-", "jury-", "fusion-", "course-", "stage-", "scope-", "council-")) and not p.stem.endswith("-selection"):
                link = obj.get("lock", obj.get("selection"))
                record["selection"] = p.stem + "-selection.json"
                record["linked_sha256"] = link
                paired[p.name] = obj
            elif p.name.endswith("-selection.json"):
                paired[p.name] = obj
            if not counts:
                record["skipped"] = "No recognized metric tables."
        except (KeyError, TypeError, ValueError, IndexError, ArithmeticError) as err:
            record["error"] = str(err)[:200]
    for name, record in files.items():
        if "selection" in record:
            other = files.get(record["selection"])
            if not other or other["sha256"] != record["linked_sha256"]:
                record["error"] = "selection SHA mismatch"
            else:
                record["checks"]["selection_links"] += 1
                try:
                    selected(paired[name], paired[record["selection"]], record["checks"])
                except (KeyError, TypeError, ValueError, IndexError) as err:
                    record["error"] = str(err)[:200]
        overall.update(record["checks"])
    errors = [name for name, row in files.items() if "error" in row]
    skipped = [name for name, row in files.items() if "skipped" in row]
    sources = {s: sha((ROOT/s).read_bytes()) for s in
               ["tools/verify_dev38.py", "tools/scoreboard38.py", "spanver/evaluate.py"]}
    return dict(version=1, passed=not errors and not skipped, inputs=len(files), errors=errors,
                skipped=skipped, checked=overall, sources=sources, patterns=PATTERNS, files=files,
                scope="Development aggregates only. No documents, predictions, held scores or recursive scans.",
                population_from_development_aggregates=POPULATION,
                exclusions="No model reruns, split verification, external selection files, AUC, timing or utility checks.",
                formulas="P=tp/(tp+fp), R=tp/(tp+fn), F1=2tp/(2tp+fp+fn), FPR=fp/(fp+tn). Zero divisor yields 0. Span TN and FPR are null. Exact numeric equality.",
                replay="python -I -B tools/verify_dev38.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh only the dev-audit.json snapshot")
    args = parser.parse_args()
    obj = report()
    data = (json.dumps(obj, sort_keys=True, indent=1, ensure_ascii=False, allow_nan=False)+"\n").encode()
    check(not OUTPUT.is_symlink() and OUTPUT.resolve() == OUTPUT, "output path")
    if args.write:
        if OUTPUT.exists():
            previous = json.loads(OUTPUT.read_bytes())
            check(previous.get("replay") == obj["replay"], "refuse to overwrite unrelated file")
        OUTPUT.write_bytes(data)
    elif not OUTPUT.is_file() or OUTPUT.read_bytes() != data:
        raise SystemExit("Development snapshot differs. Review the input changes before using --write.")
    print(sha(data), obj["inputs"], "files", dict(obj["checked"]))
    for key in obj["errors"] + obj["skipped"]:
        print(key, obj["files"][key].get("error", "skipped"))
    if not obj["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
