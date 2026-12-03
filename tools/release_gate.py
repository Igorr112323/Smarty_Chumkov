"""Fail-closed delivery gate. Never publish a partial bundle as contract completion."""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import sha256, write_json

REQUIRED = {f"M{index}" for index in range(1, 21)}
ASSETS = {"package.zip": "spanver-*.zip", "spanver.exe": "spanver.exe", "model_head.json": "model_head.json", "weights.zip": "weights.zip", "model_provenance.json": "model_provenance.json"}


def validate_snapshot(snapshot, sha):
    rows = snapshot.get("metrics", [])
    if snapshot.get("source_sha") != sha or snapshot.get("all_closed") is not True:
        raise ValueError("release requires a fully accepted CI snapshot of this exact source SHA")
    if len(rows) != len(REQUIRED) or {row.get("metric") for row in rows} != REQUIRED:
        raise ValueError("all M1-M20 must be present exactly once")
    for row in rows:
        if row.get("closed") is not True or not row.get("status", "").startswith("PASS"):
            raise ValueError(f"unclosed metric: {row.get('metric')}")
        if not row.get("run_url", "").startswith("https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/"):
            raise ValueError("every metric needs its acceptance run")


def stage(source, target):
    source, target = Path(source), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    files = {}
    for name, pattern in ASSETS.items():
        found = sorted(source.rglob(pattern))
        if len(found) != 1 or not found[0].is_file():
            raise ValueError(f"expected exactly one {pattern}; found {len(found)}")
        if found[0].is_symlink() or not found[0].resolve().is_relative_to(source.resolve()):
            raise ValueError("artifact path must not escape its staging directory")
        shutil.copyfile(found[0], target / name)
        files[name] = {"bytes": (target / name).stat().st_size, "sha256": sha256(target / name)}
    if files["package.zip"]["bytes"] > 600000 or files["spanver.exe"]["bytes"] > 9000000:
        raise ValueError("delivery size limit exceeded")
    return files


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--assets", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--out", default="out/release")
    args = parser.parse_args(argv)
    report = {"source_sha": args.sha, "all_pass": False}
    try:
        snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
        validate_snapshot(snapshot, args.sha)
        report["assets"] = stage(args.assets, args.out)
        report["acceptance_runs"] = sorted({row["run_url"] for row in snapshot["metrics"]})
        report["all_pass"] = True
    except (ValueError, OSError, KeyError) as error:
        report["error"] = str(error)
    write_json(Path(args.out) / "release.json", report)
    if report["all_pass"]:
        files = sorted(path for path in Path(args.out).iterdir() if path.is_file() and path.name != "SHA256SUMS")
        (Path(args.out) / "SHA256SUMS").write_text("".join(f"{sha256(path)}  {path.name}\n" for path in files), encoding="utf-8")
        notes = ("Source SHA: " + args.sha + "\n\n## Assets / SHA256\n\n"
                 + "| File | Bytes | SHA256 |\n|---|---:|---|\n"
                 + "".join(f"| {name} | {item['bytes']} | `{item['sha256']}` |\n" for name, item in sorted(report['assets'].items()))
                 + "\nSHA256SUMS is attached to this Release.\n\nAcceptance runs:\n"
                 + "\n".join(report["acceptance_runs"]) + "\n")
        (Path(args.out) / "release-notes.md").write_text(notes, encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
