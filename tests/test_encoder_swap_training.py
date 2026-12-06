"""CI-only isolation; no head/encoder fitting or product inference locally."""
import pytest
from tools import compare_encoder_swap


def test_replacement_fit_refuses_local_before_any_matrix_or_registry(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(compare_encoder_swap,'fit',lambda *a,**k:pytest.fail('local fit forbidden'))
    monkeypatch.setattr(compare_encoder_swap,'load_registry',lambda *a,**k:pytest.fail('data must not open'))
    with pytest.raises(SystemExit) as error:
        compare_encoder_swap.main(['--repeat-matrix','not-opened','--parameters','not-opened'])
    assert error.value.code==2
