"""Fetch verified public Check-annotation evidence, never artifact redirect URLs."""
import argparse
import base64
import hashlib
import json
import subprocess
import sys
import zlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.annotate_evidence import MAX_BYTES, PUBLIC_FILES, TITLE

REPOSITORY = "Igorr112323/Smarty_Chumkov"


def gh_json(*args):
    return json.loads(subprocess.check_output(["gh", *args], text=True))


def reconstruct(frames):
    if not frames:
        raise ValueError("empty evidence")
    first = frames[0]
    if first["name"] not in PUBLIC_FILES or first["encoding"] != "zlib-base64":
        raise ValueError("not public evidence")
    if not 0 < first["bytes"] <= MAX_BYTES or not 1 <= first["parts"] <= 200:
        raise ValueError("invalid report limits")
    fields = ("name", "sha256", "bytes", "parts", "encoding", "source")
    if any(any(frame[key] != first[key] for key in fields) for frame in frames):
        raise ValueError("inconsistent evidence chunks")
    parts = {frame["part"]: frame["data"] for frame in frames}
    if set(parts) != set(range(1, first["parts"] + 1)):
        raise ValueError("incomplete evidence chunks")
    compressed = base64.b64decode("".join(parts[index] for index in sorted(parts)), validate=True)
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, first["bytes"] + 1)
    if len(raw) != first["bytes"] or not decoder.eof or decoder.unused_data or hashlib.sha256(raw).hexdigest() != first["sha256"]:
        raise ValueError("CI evidence size/SHA mismatch")
    json.loads(raw)
    return raw


def fetch(run_id, out):
    run = gh_json("api", f"repos/{REPOSITORY}/actions/runs/{run_id}")
    jobs = gh_json("api", f"repos/{REPOSITORY}/actions/runs/{run_id}/jobs?per_page=100")["jobs"]
    collected = defaultdict(list)
    original_runs = {}
    for job in jobs:
        annotations = gh_json("api", f"repos/{REPOSITORY}/check-runs/{job['id']}/annotations?per_page=100")
        for annotation in annotations:
            if annotation.get("title") != TITLE:
                continue
            try:
                frame = json.loads(annotation["message"])
            except ValueError:
                print(f"Ignoring truncated legacy Check annotation from job {job['id']}")
                continue
            source_id = int(frame["source"]["run_id"])
            if source_id == run["id"]:
                source_run = run
            else:
                # Republished artifacts must still point to an actual original CI run.
                if source_id not in original_runs:
                    original_runs[source_id] = gh_json("api", f"repos/{REPOSITORY}/actions/runs/{source_id}")
                source_run = original_runs[source_id]
            if frame["source"]["sha"] != source_run["head_sha"] or frame["source"]["run_url"] != source_run["html_url"]:
                raise ValueError("annotation source identity does not match GitHub run metadata")
            collected[(source_id, job["id"], frame["name"], frame["sha256"], json.dumps(frame["source"], sort_keys=True))].append(frame)
    # Full public manifests/fingerprints exceed native Check message limits.
    # Manual acceptance publishes them as collapsed issue comments, never held text.
    public_issues = set()
    for job in jobs:
        if job.get('conclusion') == 'skipped':
            continue
        name = job.get('name', '')
        if 'held-acceptance' in name or 'public-evidence' in name:
            public_issues.add(26)
        for label, issue in (('v6-oof', 28), ('v6-next', 28), ('levers-v6', 28), ('auxiliary-data-v6', 28), ('gold-review-v6', 28), ('session-v5-control', 28), ('runtime-repair', 28), ('selective-recall', 28), ('free-selector', 28), ('paired-verifier', 28), ('fnfp-campaign', 28), ('runtime-lab', 28), ('augmentation', 28), ('decoder', 28), ('multierror', 28), ('encoder-adapter', 24), ('encoder-provision', 24), ('encoder-swap', 24), ('contract-share', 15)):
            if label in name:
                public_issues.add(issue)
    native_names = {(source_id, name) for source_id, _, name, _, _ in collected}
    for issue in sorted(public_issues):
        page = 1
        while True:
            comments = gh_json("api", f"repos/{REPOSITORY}/issues/{issue}/comments?per_page=100&page={page}")
            for comment in comments:
                if issue != 26 and comment.get('user', {}).get('login') != 'github-actions[bot]':
                    continue
                body = comment.get("body", "")
                if not body.startswith("<!--117812-evidence-->"):
                    continue
                try:
                    frame = json.loads(body.split("```json\n", 1)[1].split("\n```", 1)[0])
                except (ValueError, IndexError):
                    continue
                if str(frame.get("emitter_run_id")) != str(run_id):
                    continue
                source_id = int(frame["source"]["run_id"])
                # Prefer the already verified native Check copy; public bot
                # comments fill only reports too large for Check annotations.
                if issue != 26 and (source_id, frame['name']) in native_names:
                    continue
                if source_id == run["id"]:
                    source_run = run
                else:
                    if source_id not in original_runs:
                        original_runs[source_id] = gh_json("api", f"repos/{REPOSITORY}/actions/runs/{source_id}")
                    source_run = original_runs[source_id]
                if frame["source"]["sha"] != source_run["head_sha"] or frame["source"]["run_url"] != source_run["html_url"]:
                    raise ValueError("comment evidence source does not match GitHub run")
                collected[(source_id, f"public-{run_id}", frame["name"], frame["sha256"], json.dumps(frame["source"], sort_keys=True))].append(frame)
            if len(comments) < 100:
                break
            page += 1
    count = 0
    for (source_id, job_id, name, digest, _source_identity), parts in collected.items():
        source_run = run if source_id == run["id"] else original_runs[source_id]
        directory = Path(out) / str(source_id)
        directory.mkdir(parents=True, exist_ok=True)
        identity = {"head_sha": source_run["head_sha"], "run_url": source_run["html_url"], "run_id": source_id, "run_attempt": source_run["run_attempt"], "workflow": source_run["name"], "event": source_run["event"], "conclusion": source_run["conclusion"], "transport_run_id": run["id"]}
        (directory / "_run.json").write_text(json.dumps(identity, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        raw = reconstruct(parts)
        target = directory / str(job_id) / name
        # A comparison can publish baseline-speed/bench.json AND replacement-
        # speed/bench.json from ONE job. Never silently overwrite one digest.
        if target.exists() and target.read_bytes() != raw:
            target = directory / str(job_id) / digest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        count += 1
    print(f"Read {count} public CI reports from Check annotations of run {run_id}")
    return count


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=int, required=True)
    parser.add_argument("--out", default="out/ci-evidence")
    args = parser.parse_args(argv)
    fetch(args.run, args.out)


if __name__ == "__main__":
    main()
