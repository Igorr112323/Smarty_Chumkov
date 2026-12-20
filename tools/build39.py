"""Assemble the reproducible series 39 delivery package.

The package is a pure-standard-library Python runtime plus the frozen model
blob; it is built deterministically (fixed timestamps, fixed order) so that two
builds from the same tree produce the same bytes.
"""
import argparse
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "spanver-final39-1.0.0"
FILES = [
    ("spanver/__init__.py", "spanver/__init__.py"),
    ("spanver/final39.py", "spanver/final39.py"),
    ("spanver/final39_feat.py", "spanver/final39_feat.py"),
    ("spanver/protocol_candidates.py", "spanver/protocol_candidates.py"),
    ("spanver/release39_cli.py", "spanver/release39_cli.py"),
    ("spanver/final39.zlib", "spanver/final39.zlib"),
    ("docs/reports/release39/package/README.md", "README.md"),
    ("docs/reports/release39/package/REPRODUCE.md", "REPRODUCE.md"),
]
STAMP = (2026, 12, 20, 0, 0, 0)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def build(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    archive = out_dir / f"{NAME}.zip"
    members = [(target, (ROOT / source).read_bytes()) for source, target in FILES]
    sums = "\n".join(f"{sha(data)}  {target}" for target, data in members) + "\n"
    members.append(("SHA256SUMS", sums.encode("utf-8")))
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        for target, data in members:
            info = zipfile.ZipInfo(f"{NAME}/{target}", date_time=STAMP)
            info.external_attr = 0o644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            bundle.writestr(info, data)
    (out_dir / "SHA256SUMS").write_text(sums, encoding="utf-8")
    report = dict(archive=archive.name, bytes=archive.stat().st_size,
                  sha256=sha(archive.read_bytes()),
                  files=[dict(path=target, sha256=sha((ROOT / source).read_bytes()),
                              bytes=(ROOT / source).stat().st_size) for source, target in FILES])
    (out_dir / "package.json").write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n",
                                         encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="artifacts/release39")
    args = parser.parse_args()
    report = build(Path(args.out))
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
