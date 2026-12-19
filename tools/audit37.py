"""Offline arithmetic and digest check. This tool has no dataset access."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import zipfile


def check(ok, name):
    if not ok:
        raise ValueError(name)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def arithmetic(m):
    t, p, n, z = (m[k] for k in ("tp", "fp", "fn", "tn"))
    check(all(type(v) is int and v >= 0 for v in (t,p,n)), "nonnegative counts")
    check(z is None or type(z) is int and z >= 0, "TN")
    def div(a, b):
        return a / b if b else 0.
    for name, expected in (("precision",div(t,t+p)), ("recall",div(t,t+n)),
                           ("f1",div(2*t,2*t+p+n)), ("fpr",None if z is None else div(p,p+z))):
        check(m[name] == expected, name)
    return (t,p,n,z)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path, default=Path("docs/reports/release37"))
    parser.add_argument("--binaries", type=Path)
    opts = parser.parse_args()
    path = opts.report
    def read(name):
        return json.loads((path / (name + ".json")).read_bytes())
    def sha(name):
        return digest((path / (name + ".json")).read_bytes())
    lock, notice, receipt = map(read, ("freeze","opened","result"))
    check(sha("freeze") == receipt["freeze_sha256"] == notice["freeze_sha256"] ==
          "039120ca82a2d165a9be2544d923040eaea184c3816fe54e0ae0dd3e7df3ec3f", "freeze")
    check(sha("result") == "d970dc2897ce84fff450ffa90156e06918c95a258df58fb2303b51a0d2724456", "result")
    check(sha("opened") == receipt["intent_sha256"] and notice["attempts_allowed"] == 1, "journal")
    check(sha("preflight") == lock["preflight_sha256"], "preflight")
    dates = [datetime.datetime.fromisoformat(r["utc"]) for r in (read("preflight"), lock, notice, receipt)]
    check(dates == sorted(dates), "chronology")
    cfg = lock["config"]
    check(cfg == read("preflight")["config"], "validation configuration")
    for k,v in cfg["sha256"].items():
        if k.startswith("docs/reports/release37/"):
            check(digest((path / Path(k).name).read_bytes()) == v, k)
    check(receipt["split_sha256"] == cfg["expected"]["sha256"] and
          receipt["source_sha256"] == cfg["source_sha256"], "dataset identities in receipt")
    check(receipt["integrity"]["ok"] and receipt["qc"]["ok"] and receipt["source_rows"] == 1200, "QC")
    result = receipt["results"]
    check(cfg["expected"]["pairs"] == result["n_pairs"] == receipt["predictor_calls"] == 351, "scope")
    for key in ("span_level","token_level","pair_existence","fragment_candidate_level"):
        m = result[key]
        counts = arithmetic(m)
        print(key, *counts, "F1", m["f1"], "FPR", m["fpr"])
    check(sum(arithmetic(result["pair_existence"])) == 351, "answers")
    check(result["span_level"]["tp"] + result["span_level"]["fn"] == cfg["expected"]["spans"], "gold")
    cand = result["fragment_candidate_level"]
    check(sum(arithmetic(cand)) == cand["candidate_universe_size"], "candidate count")
    check(cand["tp"]+cand["fp"]+cand["out_of_universe_predictions"] ==
          result["span_level"]["tp"]+result["span_level"]["fp"], "predicted count")
    for step in read("series"):
        check(step["min"] == min(step[k]["total"]["span"]["f1"] for k in ("t","c")), "minimum")
        for k in ("t","c"):
            arm = step[k]
            check(arm["total"]["n"] == 551 and len(arm["folds"]) == 5, "OOF")
            for level in ("span","token","answer","candidate"):
                arithmetic(arm["total"][level])
    if opts.binaries:
        for name in ("spanver.exe","spanver-0.2.3.zip"):
            file = opts.binaries / name
            expected, = [v for k,v in cfg["sha256"].items() if k.endswith("/" + name)]
            check(digest(file.read_bytes()) == expected, name)
        with zipfile.ZipFile(file) as z:
            check(z.testzip() is None, "ZIP CRC")
            for k,v in cfg["sha256"].items():
                if k.startswith("spanver/"):
                    check(digest(z.read(k)) == v, k)
        print("EXE and ZIP match freeze")
    print("Arithmetic and receipt checks passed")


if __name__ == "__main__":
    main()
