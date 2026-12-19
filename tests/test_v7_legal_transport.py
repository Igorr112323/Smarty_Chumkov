"""Authored HTTP/archive bytes and metadata only; NO real volume requests."""
from copy import deepcopy
import base64
import hashlib
import io
from pathlib import Path
import shutil

import pytest
from tools import v7_legal_transport as t, v7_legal_prepare as p
from test_v7_legal_prepare import ci, xml, dump, ROOT


def source_ci(monkeypatch):
    ci(monkeypatch); monkeypatch.setenv("SPANVER_V7_NEXT_COMMON_STAGE", "legal-source")
    monkeypatch.setenv("GITHUB_JOB", "legal_source")


def blob(raw):
    sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return {"sha": sha, "size": len(raw), "encoding": "base64", "content": base64.b64encode(raw).decode()}


def test_metadata_requires_both_strong_bytes_and_git_blob_identity():
    raw = b"AUTHORED NOTICE METADATA\n"; value = blob(raw)
    approval = {"metadata_files": {"unit": {"git_blob_sha1": value["sha"], "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}}}
    assert t.pinned_metadata("unit", approval, get_blob=lambda _: value) == raw
    for field in ("sha", "size", "encoding", "content"):
        changed = deepcopy(value)
        changed[field] = {"sha": "a" * 40, "size": len(raw) + 1, "encoding": "other", "content": base64.b64encode(b"wrong").decode()}[field]
        with pytest.raises(ValueError): t.pinned_metadata("unit", approval, get_blob=lambda _: changed)


def contracts():
    approval = p.read(ROOT / p.APPROVAL)
    md5 = approval["upstream_payload_manifest"]["lite_volume_md5"]
    data = "\r\n".join(t.BASE_URL + name for name in md5) + "\r\n" + t.BASE_URL + "corpus_xml_full.zip\r\n"
    checksums = "\n".join(value + "  " + name for name, value in md5.items()) + "\n"
    return data.encode(), checksums.encode(), approval


def test_only_the_five_pinned_lite_urls_are_ever_selected():
    data, md5, approval = contracts()
    result = t.volume_contract(data, md5, approval)
    assert len(result) == 5 and all("_lite." in e["url"] for e in result)
    for mutated_data, mutated_md5 in ((data.replace(b"https:", b"http:", 1), md5),
                                     (data + data.splitlines()[0] + b"\n", md5),
                                     (data, md5.replace(md5.splitlines()[0][:32], b"0" * 32)),
                                     (data, md5 + md5.splitlines()[0] + b"\n")):
        with pytest.raises(ValueError): t.volume_contract(mutated_data, mutated_md5, approval)


class Response(io.BytesIO):
    status = 200
    def __init__(self, raw, url, *, length=None):
        super().__init__(raw); self.url = url
        self.headers = {"Content-Length": str(len(raw) if length is None else length)}
    def geturl(self): return self.url


class Opener:
    def __init__(self, response, events): self.response, self.events = response, events
    def open(self, request, timeout):
        self.events.append("HTTP_request"); assert timeout == 90
        return self.response


def test_streamed_volume_hashes_and_durable_intent_precede_fake_HTTP(tmp_path, monkeypatch):
    source_ci(monkeypatch); events = []
    raw = b"AUTHORED-ARCHIVE-VOLUME-NOT-CORPUS"
    name = "corpus_xml_lite.z01"; url = t.BASE_URL + name
    original = p._journal
    def journal(path, event): original(path, event); events.append(event["phase"])
    monkeypatch.setattr(p, "_journal", journal)
    result = t.download_volume({"name": name, "url": url, "md5": hashlib.md5(raw).hexdigest()}, tmp_path / name,
        journal=tmp_path / "access.jsonl", identity={"authored": True}, opener=Opener(Response(raw, url), events))
    assert events == ["intent_before_pinned_volume_request", "HTTP_request", "volume_intake_hashed"]
    assert result["sha256"] == hashlib.sha256(raw).hexdigest() and result["md5"] == hashlib.md5(raw).hexdigest()
    assert result["SHA256_is_observed_at_CI_intake_NOT_upstream_signature"]


@pytest.mark.parametrize("mutation", ("redirect", "wrong_md5", "truncated", "overflow", "encoded", "missing_length", "oversize", "wrong_URL", "full_volume", "wrong_job", "local"))
def test_no_source_redirect_truncation_or_unbounded_transport(tmp_path, monkeypatch, mutation):
    source_ci(monkeypatch); events = []
    name = "corpus_xml_lite.zip"; raw = b"UNIT-ONLY"; url = t.BASE_URL + name
    spec = {"name": name, "url": url, "md5": hashlib.md5(raw).hexdigest()}; response = Response(raw, url)
    if mutation == "redirect": response.url = "https://example.invalid/unapproved"
    elif mutation == "wrong_md5": spec["md5"] = "0" * 32
    elif mutation == "truncated": response.headers["Content-Length"] = str(len(raw) + 1)
    elif mutation == "overflow": response.headers["Content-Length"] = "1"
    elif mutation == "encoded": response.headers["Content-Encoding"] = "gzip"
    elif mutation == "missing_length": del response.headers["Content-Length"]
    elif mutation == "oversize": response.headers["Content-Length"] = str(t.MAX_VOLUME_BYTES + 1)
    elif mutation == "wrong_URL": spec["url"] += "?arbitrary=1"
    elif mutation == "full_volume": spec["name"] = "corpus_xml_full.zip"
    elif mutation == "wrong_job": monkeypatch.setenv("GITHUB_JOB", "other_job")
    else: monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    with pytest.raises(ValueError):
        t.download_volume(spec, tmp_path / name, journal=tmp_path / "access.jsonl", identity={}, opener=Opener(response, events))
    if mutation in {"wrong_URL", "full_volume", "wrong_job", "local"}: assert not events


def listing(path="acts/unit.xml", *, size=100, extra="", attrs="A_ -rw-r--r--", folder="-"):
    return f"Path = {path}\nFolder = {folder}\nSize = {size}\nPacked Size = 50\nAttributes = {attrs}\nEncrypted = -\n{extra}"


def test_complete_explicit_XML_member_pool_and_named_non_XML_exclusions():
    entries, others = t.archive_members(listing() + "\n" + listing("notes/notice.txt"))
    assert entries == [{"path": "acts/unit.xml", "bytes": 100}]
    assert others == [{"path": "notes/notice.txt", "reason": "non_XML_other_material_not_extracted"}]
    entries, _ = t.archive_members(listing("acts", size=0, attrs="D", folder="+") + "\n" + listing())
    assert len(entries) == 1


@pytest.mark.parametrize("mutation", ("traversal", "absolute", "alias", "backslash", "newline", "duplicate", "symlink", "hardlink", "device", "encrypted", "zero", "huge", "too_many", "total_budget", "non_XML_only", "ambiguous_size"))
def test_archive_alias_links_or_bombs_fail_before_extraction(monkeypatch, mutation):
    value = listing()
    if mutation == "traversal": value = listing("../escape.xml")
    elif mutation == "absolute": value = listing("/escape.xml")
    elif mutation == "alias": value = listing("acts/./unit.xml")
    elif mutation == "backslash": value = listing("acts\\unit.xml")
    elif mutation == "newline": value = listing("acts/\nunit.xml")
    elif mutation == "duplicate": value += "\n" + listing()
    elif mutation == "symlink": value = listing(attrs="A_ lrwxrwxrwx")
    elif mutation == "hardlink": value = listing(extra="Hard Link = other.xml\n")
    elif mutation == "device": value = listing(attrs="A_ crw-r--r--")
    elif mutation == "encrypted": value = value.replace("Encrypted = -", "Encrypted = +")
    elif mutation == "zero": value = listing(size=0)
    elif mutation == "huge": value = listing(size=p.MAX_XML_BYTES + 1)
    elif mutation == "too_many": monkeypatch.setattr(p, "MAX_XML_FILES", 1); value += "\n" + listing("acts/other.xml")
    elif mutation == "total_budget": monkeypatch.setattr(p, "MAX_TOTAL_XML_BYTES", 99)
    elif mutation == "non_XML_only": value = listing("notes/readme.md")
    else: value = listing(extra="Size = 200\n")
    with pytest.raises(ValueError): t.archive_members(value)


def test_failed_durable_intent_prevents_even_a_fake_HTTP_request(tmp_path, monkeypatch):
    source_ci(monkeypatch)
    monkeypatch.setattr(p, "_journal", lambda *_: (_ for _ in ()).throw(RuntimeError("journal unavailable")))
    class Refuse:
        def open(self, *_a, **_kw): raise AssertionError("network must not be reached")
    with pytest.raises(RuntimeError, match="journal unavailable"):
        t.download_volume({"name": "corpus_xml_lite.zip", "url": t.BASE_URL + "corpus_xml_lite.zip", "md5": "a" * 32},
                          tmp_path / "corpus_xml_lite.zip", journal=tmp_path / "access.jsonl", identity={}, opener=Refuse())


def test_authored_source_job_seals_manifest_before_catalog_XML_parse(tmp_path, monkeypatch):
    source_ci(monkeypatch)
    for name in (p.APPROVAL, p.LICENSE_RESOLUTION, p.EXCLUSIONS):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(ROOT / name, tmp_path / name)
    dump(tmp_path / p.COMMON_PLAN, {"AUTHORED": "common plan fixture"})
    common = {"legal_license_resolution_sha256": p.sha256(tmp_path / p.LICENSE_RESOLUTION)}
    monkeypatch.setattr(p, "approved_scope", lambda **_kw: ({}, common))
    data, md5, _approval = contracts()
    monkeypatch.setattr(t, "pinned_metadata", lambda name, *_a, **_kw: data if name == "data.txt" else md5 if name == "md5sum.txt" else b"AUTHORED METADATA")
    def volume(spec, path, **kw):
        path.write_bytes(b"AUTHORED VOLUME"); return {"name": spec["name"], "bytes": 15, "md5": spec["md5"], "sha256": p.sha256(path)}
    monkeypatch.setattr(t, "download_volume", volume)
    raw = xml()
    def extract(archive, directory, entries, *, listing_file):
        directory.mkdir(); target = directory / "acts/unit.xml"; target.parent.mkdir(); target.write_bytes(raw)
    seal = t.source_job(root=tmp_path, extract=extract, list_archive=lambda _: listing(size=len(raw)))
    manifest = p.read(tmp_path / p.SOURCE_MANIFEST)
    assert seal["manifest_sha256"] == p.sha256(tmp_path / p.SOURCE_MANIFEST)
    assert seal["volume_count"] == 5 and seal["XML_files"] == 1
    assert manifest["xml_files"] == [{"path": "xml/acts/unit.xml", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}]
    assert not manifest["source_XML_parsed"] and not seal["XML_parsing_started"]
    assert manifest["observed_SHA256_sealed_before_XML_parsing"]
    assert not (tmp_path / p.OUT).exists()
    with pytest.raises(ValueError, match="one-use"):
        t.source_job(root=tmp_path)
