"""Unit tests use synthetic fixtures, never the repository's raw corpora.

Loaded before test collection. The inherited sitecustomize installs the same
Python-open guard in child interpreters; acceptance env flags do not bypass it.
This is regression protection against accidental access, not an OS sandbox.
"""
import pytest
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ISOLATION = ROOT / "tests/isolation"
sys.path.insert(0, str(ISOLATION))

from unit_data_guard import install

install()
previous = [entry for entry in os.environ.get("PYTHONPATH", "").split(os.pathsep) if entry]
paths = dict.fromkeys([str(ISOLATION), str(ROOT), *previous])
os.environ["PYTHONPATH"] = os.pathsep.join(paths)


@pytest.fixture
def make_test_link():
    """Skip only the specific Windows missing-privilege condition."""
    def link_to(link, target):
        try:
            link.symlink_to(target)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                pytest.skip("Windows account cannot create symbolic links (1314)")
            raise
    return link_to
