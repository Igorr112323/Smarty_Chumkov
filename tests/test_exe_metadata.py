import subprocess
import sys
from types import SimpleNamespace

from spanver import __version__
from tools import exe_smoke


def test_version_command_works_without_subcommand():
    result=subprocess.run([sys.executable,'-m','spanver','--version'],capture_output=True,text=True,check=True)
    assert result.stdout.strip()=='spanver '+__version__


def test_windows_build_facts_are_measured_not_claimed(monkeypatch):
    monkeypatch.setattr(exe_smoke.sys,'getwindowsversion',lambda:SimpleNamespace(major=10,build=26100),raising=False)
    result=exe_smoke.platform_facts()
    assert result['windows_10_plus'] and result['windows_build']==26100
    monkeypatch.setattr(exe_smoke.sys,'getwindowsversion',lambda:SimpleNamespace(major=6,build=7601),raising=False)
    assert not exe_smoke.platform_facts()['windows_10_plus']
