"""Launch the assembled package from a checkout without changing user file paths."""
import sys
import tempfile
from pathlib import Path

from tools.prepare_delivery import stage

def main():
    with tempfile.TemporaryDirectory(prefix='sv117812-') as directory:
        stage(Path(directory), build=False)
        sys.path.insert(0, directory)
        from spanver.cli import main as cli
        return cli()

if __name__ == "__main__":
    raise SystemExit(main())
