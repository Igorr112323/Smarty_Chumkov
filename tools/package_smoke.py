"""Test the extracted delivery, not the checkout; deny all socket connections."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tools.protocol_common import provenance, write_json

BOOTSTRAP = """
import socket, runpy, sys

def denied(*args, **kwargs):
    raise RuntimeError('network forbidden in package smoke')
socket.socket.connect = denied
socket.socket.connect_ex = denied
socket.create_connection = denied
sys.argv = ['spanver', 'verify', '--answer', 'Завод выпускает детали.', '--document', 'Завод выпускает детали.']
runpy.run_module('spanver', run_name='__main__')
"""


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    report = {"provenance": provenance(), "all_pass": False, "backend": "lexical", "model_backend_verified": False}
    with tempfile.TemporaryDirectory() as folder:
        with zipfile.ZipFile(args.zip) as archive:
            archive.extractall(folder)
        environment = dict(os.environ)
        environment.pop("PYTHONPATH", None)
        result = subprocess.run([sys.executable, "-S", "-c", BOOTSTRAP], cwd=folder, env=environment, text=True, capture_output=True, timeout=30)
        report.update(returncode=result.returncode, stderr=result.stderr)
        try:
            payload = json.loads(result.stdout)
            report["result"] = payload
            report["all_pass"] = result.returncode == 0 and payload["spans"] == [] and 0 <= payload["ai_share"] <= 1
        except (ValueError, KeyError, TypeError):
            report["stdout"] = result.stdout
    write_json(args.output, report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
