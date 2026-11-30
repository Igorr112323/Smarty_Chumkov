"""Безопасность локального HTTP-сервера.

Продукт обрабатывает чувствительные документы, поэтому проверяем:
  * адрес по умолчанию — только loopback;
  * сетевой доступ требует явного флага и явно отказывает без него;
  * лимит размера запроса работает и не читает тело в память;
  * вход валидируется по типам и длинам;
  * внутренние ошибки не отдают трассировку наружу.
"""

import json
import socket
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

from spanver import api
from spanver.api import DEFAULT_HOST, Handler, serve


def start(host="127.0.0.1", **kwargs):
    test_handler = type("TestHandler", (Handler,), {})
    test_handler.backend = "lexical"
    test_handler.allowed_hosts = None if kwargs.get("allow_remote") else {
        "127.0.0.1", "localhost",
    }
    test_handler.max_request_bytes = kwargs.get("max_request_bytes", api.DEFAULT_MAX_REQUEST_BYTES)
    server = ThreadingHTTPServer((host, 0), test_handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server


def post(port, payload, headers=None):
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/verify",
        data=body,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.status, json.loads(response.read().decode("utf-8"))


def post_raw(port, body, headers=None):
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/verify",
        data=body,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()


def test_default_host_is_loopback():
    assert DEFAULT_HOST == "127.0.0.1"


def test_serve_refuses_non_loopback_without_explicit_flag(monkeypatch):
    called = {}

    def fake_server(*args, **kwargs):
        called["address"] = args[0]
        raise KeyboardInterrupt

    monkeypatch.setattr(api, "ThreadingHTTPServer", fake_server)
    with pytest.raises(ValueError):
        serve(port=0, host="0.0.0.0")
    assert "address" not in called, "сервер не должен подниматься на 0.0.0.0 без флага"


def test_serve_allows_remote_with_flag_and_warns(monkeypatch, capsys):
    def fake_server(address, handler):
        raise StartupAbort

    class StartupAbort(Exception):
        pass

    monkeypatch.setattr(api, "ThreadingHTTPServer", fake_server)
    api_abort = None
    try:
        serve(port=0, host="0.0.0.0", allow_remote=True)
    except StartupAbort:
        pass
    err = capsys.readouterr().err
    assert "ВНИМАНИЕ" in err
    assert "0.0.0.0" in err


def test_verify_endpoint_returns_contract_fields():
    server = start()
    try:
        port = server.server_address[1]
        status, payload = post(port, {"answer": "В 1990 году выпущено 1200 деталей.", "document": "Завод."})
        assert status == 200
        assert set(payload) == {"spans", "ai_share", "meta"}
        assert 0.0 <= payload["ai_share"] <= 1.0
        names = payload["meta"]["token_features"]["names"]
        assert names == [
            "doc_attention_share",
            "attention_entropy",
            "cos_proximity",
            "doc_overlap",
            "uncertainty",
        ]
    finally:
        server.shutdown()
        server.server_close()


def test_oversized_request_is_rejected_without_reading_body():
    server = start(max_request_bytes=1024)
    try:
        port = server.server_address[1]
        big = b"x" * 5000
        status, body = post_raw(port, json.dumps({"answer": big.decode(), "document": ""}).encode())
        assert status == 413
        assert json.loads(body)["error"] == "request too large"
    finally:
        server.shutdown()
        server.server_close()


def test_too_long_answer_rejected_by_field_limit():
    server = start()
    try:
        port = server.server_address[1]
        payload = {"answer": "а" * (api.MAX_ANSWER_CHARS + 1), "document": "док"}
        status, body = post_raw(port, json.dumps(payload).encode())
        assert status == 413
        assert json.loads(body)["error"] == "answer too long"
    finally:
        server.shutdown()
        server.server_close()


def test_non_string_fields_rejected():
    server = start()
    try:
        port = server.server_address[1]
        for payload in (
            {"answer": 123, "document": "док"},
            {"answer": "текст", "document": ["список"]},
            {"answer": "текст", "document": "док", "question": {"a": 1}},
        ):
            status, body = post_raw(port, json.dumps(payload).encode())
            assert status == 400, payload
            assert "must be a string" in json.loads(body)["error"]
    finally:
        server.shutdown()
        server.server_close()


def test_non_object_json_rejected():
    server = start()
    try:
        port = server.server_address[1]
        status, body = post_raw(port, b"[1,2,3]")
        assert status == 400
        assert json.loads(body)["error"] == "json object expected"
    finally:
        server.shutdown()
        server.server_close()


def test_invalid_json_rejected():
    server = start()
    try:
        port = server.server_address[1]
        status, body = post_raw(port, b"{not json")
        assert status == 400
        assert json.loads(body)["error"] == "invalid json"
    finally:
        server.shutdown()
        server.server_close()


def test_foreign_host_header_rejected():
    """Защита от DNS-rebinding: чужой Host при loopback-режиме отбивается."""
    server = start()
    try:
        port = server.server_address[1]
        body = json.dumps({"answer": "текст", "document": "док"}).encode()
        status, raw = post_raw(port, body, headers={"Host": "evil.example.com"})
        assert status == 403
        assert json.loads(raw)["error"] == "forbidden host"
    finally:
        server.shutdown()
        server.server_close()


def test_internal_error_does_not_leak_traceback(monkeypatch):
    server = start()
    try:
        port = server.server_address[1]

        def boom(*args, **kwargs):
            raise RuntimeError("секретная внутренняя деталь")

        monkeypatch.setattr(api, "verify", boom)
        status, body = post_raw(port, json.dumps({"answer": "текст", "document": "док"}).encode())
        assert status == 500
        payload = json.loads(body)
        assert payload["error"] == "internal error"
        assert "секретная" not in body.decode("utf-8")
    finally:
        server.shutdown()
        server.server_close()


def test_page_has_no_external_resources():
    from spanver.api import PAGE

    assert "http://" not in PAGE
    assert "https://" not in PAGE
    assert "<link" not in PAGE


def test_health_and_404():
    server = start()
    try:
        port = server.server_address[1]
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=20) as response:
            assert json.loads(response.read())["status"] == "ok"
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/nope", timeout=20)
            raise AssertionError("ожидалась 404")
        except urllib.error.HTTPError as error:
            assert error.code == 404
    finally:
        server.shutdown()
        server.server_close()
