import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    executable = Path(args.exe).resolve()
    report = {"provenance": provenance(), "bytes": executable.stat().st_size, "limit_bytes": 9000000, "sha256": sha256(executable), "backend": "lexical", "model_backend_verified": False, "all_pass": False}
    environment = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}}
    with tempfile.TemporaryDirectory() as folder:
        answer = Path(folder) / "answer.txt"
        document = Path(folder) / "document.txt"
        answer.write_text("Завод выпускает детали.", encoding="utf-8")
        document.write_text("Завод выпускает детали.", encoding="utf-8")
        result = subprocess.run([str(executable), "verify", "--answer", str(answer), "--document", str(document)], cwd=folder, env=environment, capture_output=True, text=True, encoding="utf-8", timeout=45)
        report.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
        try:
            payload = json.loads(result.stdout)
            report["all_pass"] = result.returncode == 0 and report["bytes"] <= report["limit_bytes"] and payload["spans"] == []
        except (ValueError, KeyError, TypeError):
            pass
    write_json(args.output, report)
    (executable.parent / "SHA256SUMS").write_text(f"{report['sha256']}  {executable.name}\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
