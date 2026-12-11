"""Authored no-network/no-key HTTP routing and unchanged actor refusal tests."""
import pytest

from tools import qc_forward_global_actor_v6 as f, qc_train_key_transport_v6 as old


def test_global_authenticated_user_does_not_get_repository_prefix(monkeypatch):
    calls = []
    monkeypatch.setattr(f.subprocess, 'check_output', lambda cmd: calls.append(cmd) or b'{"login":"AUTHORED-actor"}')
    assert f.route_api(lambda path: pytest.fail('global endpoint must not use repo API'), 'user') == {'login': 'AUTHORED-actor'}
    assert calls == [['gh', 'api', 'user']]


@pytest.mark.parametrize('path', ['actions/runs/11', 'issues/comments/17', 'actions/artifacts/23'])
def test_repository_routes_remain_byte_identical(path, monkeypatch):
    calls = []
    monkeypatch.setattr(f.subprocess, 'check_output', lambda cmd: pytest.fail('repository routes must not use global API'))
    assert f.route_api(lambda p: calls.append(p) or {'AUTHORED': True}, path) == {'AUTHORED': True}
    assert calls == [path]


def test_same_engine_actor_mismatch_refuses_before_any_private_key_or_cipher_work(monkeypatch):
    engine = f.routed_engine()
    # The actual original forward function still compares authenticated user to
    # dispatch actor; only the URL resolution changes, not the security condition.
    assert engine.forward.__code__.co_code == old.forward.__code__.co_code
    run = {'id': 11, 'actor': {'login': 'AUTHORED-dispatcher'}}
    comment = {'user': {'login': 'github-actions[bot]'}}
    monkeypatch.setattr(engine, 'api', lambda p: run if p == 'actions/runs/11' else comment if p == 'issues/comments/17' else {'login': 'AUTHORED-WRONG'})
    monkeypatch.setattr(engine, 'check_run', lambda *a: None)
    monkeypatch.setattr(engine, 'frame', lambda c: {'AUTHORED': 'challenge'})
    monkeypatch.setattr(engine, 'validate_challenge', lambda *a: None)
    monkeypatch.setattr(engine, 'forward_payload', lambda *a, **kw: pytest.fail('wrong actor must never read private key'))
    with pytest.raises(ValueError, match='authenticated dispatch actor'):
        engine.forward(11, 17, 'preflight', private_key='AUTHORED-not-read', scratch='AUTHORED-not-created')


def test_adapter_does_not_mutate_frozen_module_or_run_binding():
    engine = f.routed_engine()
    assert old.WORKFLOW == '.github/workflows/v6-qc-ablation.yml'
    assert engine.WORKFLOW == '.github/workflows/v6-qc-preflight-completion.yml' and engine.PLAN == f.c.TECH_PLAN
    assert engine.NAMES == old.NAMES
    for name in ('check_run', 'binding', 'validate_challenge', 'forward_payload', 'opened_packets', 'serve', 'forward'):
        assert getattr(engine, name).__code__.co_code == getattr(old, name).__code__.co_code
    f.check_plan()
