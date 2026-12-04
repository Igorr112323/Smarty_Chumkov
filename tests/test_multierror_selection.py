"""Selector isolation only; no product metrics or model fitting locally."""
import pytest
from tools import select_multierror


def test_multierror_selector_refuses_local_before_registry_or_data(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(select_multierror,'load_registry',lambda *a,**k:pytest.fail('must refuse before any data IO'))
    with pytest.raises(SystemExit) as error:
        select_multierror.main(['--feature-cache','not-opened'])
    assert error.value.code==2


def test_selector_development_contains_only_the_declared_two_dev_groups():
    rows=select_multierror.development()
    assert len(rows)==48 and len({p['pair_id']for p in rows})==48
    assert sum(p['dev_group']=='old'for p in rows)==28
    assert sum(p['dev_group']=='multi'for p in rows)==20
