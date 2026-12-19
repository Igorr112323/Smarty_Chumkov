import argparse
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", required=True)
    args = parser.parse_args(argv)
    directory = Path(args.directory)
    info = json.loads((directory / "package.json").read_text(encoding="utf-8"))
    package = directory / info["package"]
    pin = (ROOT / "package.sha256").read_text(encoding="utf-8").split()[0]
    with zipfile.ZipFile(package) as archive:
        crc_error = archive.testzip()
    report = {
        "provenance": provenance(),
        "bytes": package.stat().st_size,
        "limit_bytes": 600000,
        "sha256": sha256(package),
        "pin": pin,
        "crc_error": crc_error,
        "checks": {"size": package.stat().st_size <= 600000, "pin": sha256(package) == pin == info["sha256"], "crc": crc_error is None},
    }
    report["all_pass"] = all(report["checks"].values())
    write_json(directory / "verification.json", report)
    sums = [f"{sha256(directory / name)}  {name}" for name in (info["package"], "package.json", "verification.json")]
    (directory / "SHA256SUMS").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
