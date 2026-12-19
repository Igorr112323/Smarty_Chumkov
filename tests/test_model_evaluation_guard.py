"""No local real-data quality or blind evaluation; guard precedes all data IO."""
import pytest
from tools import evaluate_ensemble


def test_postfreeze_evaluation_refuses_local_before_registry_model_or_blind_fixture(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(evaluate_ensemble,'load_registry',lambda *a,**k:pytest.fail('data must not open'))
    monkeypatch.setattr(evaluate_ensemble.ensemble,'Predictor',lambda *a,**k:pytest.fail('model must not load'))
    monkeypatch.setattr(evaluate_ensemble,'semantic',lambda *a,**k:pytest.fail('blind control must not open'))
    with pytest.raises(SystemExit) as error:evaluate_ensemble.main([])
    assert error.value.code==2
