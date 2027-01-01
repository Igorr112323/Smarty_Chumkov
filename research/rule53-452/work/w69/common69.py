"""Open train-only research harness (wave 69). No evaluator, metric, split or protocol changes."""
import collections
import hashlib
import json
import sys
import tempfile
import zipfile
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from spanver.v7_inputs import nested_graph
import tools.rule39 as r39
import tools.rule53 as r53

TRAIN_SHA = "9d435b3a0cf6663bf2b6b17d304dd3e3a87248446dba63dd140b7d54b46fa00a"
PACKAGE_SHA = "d914388828fe505412fc6b81494dea68148dbf34e2f8ea17903a2ea29a52b7ec"
WORK = Path(__file__).resolve().parent
OUT = ROOT / "research/rule53-452/outputs/wave69"


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_core():
    path = ROOT / "out/data/train.jsonl"
    assert sha256(path) == TRAIN_SHA, "train registry SHA mismatch"
    rows = [json.loads(line) for line in path.open(encoding="utf-8") if line.strip()]
    core = [r for r in rows if r["source_dataset"] in {"gold_v3", "mfava_train_v3"}]
    assert len(rows) == 2584 and len(core) == 551
    assert sum(len(r["spans"]) for r in core) == 213
    return core


def gkf_scheme(core):
    """Frozen scikit-learn GroupKFold(5) assignment on document components (label-blind)."""
    obj = json.loads((WORK / "gkf_scheme.json").read_text(encoding="utf-8"))
    assert obj["version"] == "gkf-sklearn-GroupKFold5"
    assert obj["source_component_indices"] == nested_graph(core, seed=20261203)["source_component_indices"]
    return obj["assignment"]


def schemes(core):
    v7 = nested_graph(core, seed=20261203)
    return {"v7": [v7["outer_assignment"][r["pair_id"]] for r in core],
            "gkf": gkf_scheme(core)}


def raw_predictor():
    archive = ROOT / "out/tmpbuild/spanver-0.2.3.zip"
    assert sha256(archive) == PACKAGE_SHA, "rebuild zip 0.2.3 first"
    tmp = tempfile.TemporaryDirectory()
    with zipfile.ZipFile(archive) as z:
        z.extractall(tmp.name)
    sys.path.insert(0, tmp.name)
    from spanver.product import verify
    return r53.raw_predictor_for(verify), tmp


def product_verify():
    """Full product `verify` (dict with spans + ai_share) from the frozen rebuilt package."""
    archive = ROOT / "out/tmpbuild/spanver-0.2.3.zip"
    assert sha256(archive) == PACKAGE_SHA, "rebuild zip 0.2.3 first"
    tmp = tempfile.TemporaryDirectory()
    with zipfile.ZipFile(archive) as z:
        z.extractall(tmp.name)
    sys.path.insert(0, tmp.name)
    from spanver.product import verify
    return verify, tmp


def roles(folds, k):
    """A = 3 training folds, C = (k+1)%5 calibration, T = k."""
    a = [i for i, f in enumerate(folds) if f not in {k, (k + 1) % 5}]
    c = [i for i, f in enumerate(folds) if f == (k + 1) % 5]
    t = [i for i, f in enumerate(folds) if f == k]
    return a, c, t


def flatten(block):
    b = {k: v for k, v in block.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return b


def summarize(m):
    d = {}
    for key in ("span_coverage", "span_coverage_1to1", "span_strict", "token_level",
                "pair_existence", "fragment_candidate_level"):
        b = m[key]
        d[key] = {k: b[k] for k in ("tp", "fp", "fn", "tn", "precision", "recall", "f1", "fpr")}
    return d


def add_counts(acc, m):
    for key in ("span_coverage", "span_coverage_1to1", "span_strict", "token_level",
                "pair_existence", "fragment_candidate_level"):
        if key not in acc:
            acc[key] = collections.Counter()
        for field in ("tp", "fp", "fn", "tn"):
            v = m[key].get(field)
            if v is not None:
                acc[key][field] += v


def finish(acc):
    out = {}
    for key, c in acc.items():
        tp, fp, fn, tn = c["tp"], c["fp"], c["fn"], c["tn"]
        f1 = Fraction(2 * tp, 2 * tp + fp + fn) if 2 * tp + fp + fn else Fraction(0)
        fpr = Fraction(fp, fp + tn) if tn else None
        out[key] = dict(tp=tp, fp=fp, fn=fn, tn=tn, f1=f1, fpr=fpr)
    return out


def fmt_row(name, s):
    def fr(x):
        if x is None:
            return "—"
        return f"{float(x):.6f}"
    raw = (f"cov tp{s['span_coverage']['tp']}/fp{s['span_coverage']['fp']}/fn{s['span_coverage']['fn']} "
           f"tok tp{s['token_level']['tp']}/fp{s['token_level']['fp']}/fn{s['token_level']['fn']}/tn{s['token_level']['tn']} "
           f"ans tp{s['pair_existence']['tp']}/fp{s['pair_existence']['fp']}/fn{s['pair_existence']['fn']}/tn{s['pair_existence']['tn']} ")
    return raw + (f"{name:16s} cov {fr(s['span_coverage']['f1'])}  "
            f"1to1 {fr(s['span_coverage_1to1']['f1'])}  "
            f"IoU {fr(s['span_strict']['f1'])}  "
            f"tok {fr(s['token_level']['f1'])}/{fr(s['token_level']['fpr'])}  "
            f"ans {fr(s['pair_existence']['f1'])}/{fr(s['pair_existence']['fpr'])}  "
            f"cand {fr(s['fragment_candidate_level']['fpr'])}")
