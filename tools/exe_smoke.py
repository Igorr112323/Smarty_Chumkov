import argparse
import json
import os
import platform
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, sha256, write_json
from spanver import __version__


def platform_facts():
    windows = sys.getwindowsversion() if hasattr(sys, 'getwindowsversion') else None
    return {'system': platform.system(), 'release': platform.release(), 'version': platform.version(),
            'machine': platform.machine(), 'windows_build': windows.build if windows else None,
            'windows_10_plus': bool(windows and windows.major >= 10)}


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--compare", required=True, help="Independent first-build exe for byte determinism")
    args = parser.parse_args(argv)
    executable = Path(args.exe).resolve()
    report = {"provenance": provenance(), "bytes": executable.stat().st_size, "limit_bytes": 9000000, "sha256": sha256(executable), "backend": "compact", "model_backend_verified": False, "all_pass": False}
    report['platform'] = platform_facts()
    report['model_smoke_deferred_until'] = 'Encoder runtime is tested separately with the Python package.'
    report["first_build_sha256"] = sha256(args.compare)
    report["deterministic"] = report["first_build_sha256"] == report["sha256"]
    environment = {key: value for key, value in os.environ.items() if key not in {"PYTHONPATH", "PYTHONHOME"}}
    if os.name == "nt":
        system_root = Path(os.environ["SystemRoot"])
        environment["PATH"] = str(system_root / "System32") + os.pathsep + str(system_root)
    with tempfile.TemporaryDirectory() as folder:
        answer = Path(folder) / "answer.txt"
        document = Path(folder) / "document.txt"
        answer.write_text("Завод выпускает детали.", encoding="utf-8")
        document.write_text("Завод выпускает детали.", encoding="utf-8")
        version = subprocess.run([str(executable), '--version'], cwd=folder, env=environment, capture_output=True, text=True, encoding='utf-8', timeout=45)
        report.update(version_returncode=version.returncode, version_stdout=version.stdout, version_stderr=version.stderr,
                      expected_version='spanver ' + __version__, standalone_cwd_outside_checkout=not Path(folder).is_relative_to(ROOT))
        result = subprocess.run([str(executable), "verify", "--answer", str(answer), "--document", str(document)], cwd=folder, env=environment, capture_output=True, text=True, encoding="utf-8", timeout=45)
        report.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr, launched=True)
        try:
            payload = json.loads(result.stdout)
            report["all_pass"] = (result.returncode == 0 and version.returncode == 0 and version.stdout.strip() == report['expected_version']
                                  and report['platform']['windows_10_plus'] and report['standalone_cwd_outside_checkout']
                                  and report["deterministic"] and report["bytes"] <= report["limit_bytes"]
                                  and payload["meta"]["backend"] == "compact" and payload["spans"] == [])
        except (ValueError, KeyError, TypeError):
            pass
    write_json(args.output, report)
    (executable.parent / "SHA256SUMS").write_text(f"{report['sha256']}  {executable.name}\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
