# SPDX-License-Identifier: MIT
"""Pinned RusLawOD lite transport, exclusively inside the future common CI job.

All five volumes are downloaded from the exact URLs in the pinned data.txt.
Both MD5 (upstream integrity datum, NOT authentication) and observed SHA256 are
recorded. Every archive member is inspected before extraction; only bounded
regular XML is extracted. The manifest is sealed against this run/source/plan
BEFORE the catalog adapter may parse XML. No standalone source dispatch exists.
No HTTP request, archive or corpus IO occurs on import.
"""
import base64
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from spanver import v7_legal_source_policy as policy
from spanver.v7_inputs import strict_json, valid_sha
from tools import v7_legal_prepare as p
from tools.protocol_common import provenance, sha256, write_json

MAX_VOLUME_BYTES = 4 * 1024**3
MAX_VOLUMES_BYTES = 16 * 1024**3
SEAL = "out/v7-next-common-wave/legal-source/manifest-seal.json"
SEAL_SPEC = {"schema": "v7-common-source-manifest-seal-v1", "path": SEAL,
             "producer_job": "legal_source", "same_run_and_plan_required": True,
             "upstream_MD5_is_NOT_cryptographic_authentication": True}
CHUNK = 4 * 1024 * 1024
BASE_URL = "https://storage.yandexcloud.net/rulawtexts/"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("legal source redirects are not part of the pinned URL allowlist")


def pinned_metadata(name, approval, *, get_blob=None):
    """Metadata/license bytes only. Git blob identity AND SHA256 must agree."""
    spec = approval["metadata_files"][name]
    if get_blob is None:
        def get_blob(blob):
            return strict_json(subprocess.check_output(["gh", "api", "repos/irlcode/RusLawOD/git/blobs/" + blob]))
    value = get_blob(spec["git_blob_sha1"])
    if (value.get("sha") != spec["git_blob_sha1"] or value.get("size") != spec["bytes"]
            or value.get("encoding") != "base64" or not isinstance(value.get("content"), str)):
        raise ValueError("pinned original metadata blob identity required")
    raw = base64.b64decode("".join(value["content"].split()), validate=True)
    git_sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    if len(raw) != spec["bytes"] or hashlib.sha256(raw).hexdigest() != spec["sha256"] or git_sha != spec["git_blob_sha1"]:
        raise ValueError("pinned original metadata byte/SHA256/Git binding differs")
    return raw


def volume_contract(data_raw, md5_raw, approval):
    """Use only the five pinned lite entries; never follow README instructions."""
    expected = approval["upstream_payload_manifest"]["lite_volume_md5"]
    urls = data_raw.decode("utf-8-sig").splitlines()
    if len(urls) != len(set(urls)):
        raise ValueError("duplicate upstream source URLs")
    values = {}
    for line in md5_raw.decode("utf-8-sig").splitlines():
        m = re.fullmatch(r"([0-9a-f]{32})[ \t]+\*?([^/\\\s]+)", line)
        if not m or m[2] in values:
            raise ValueError("exact unique upstream filename/MD5 metadata required")
        values[m[2]] = m[1]
    if any(urls.count(BASE_URL + name) != 1 or values.get(name) != md5 for name, md5 in expected.items()):
        raise ValueError("all five original pinned lite volumes are required")
    # The full corpus links are metadata only and are NEVER requested.
    return [{"name": name, "url": BASE_URL + name, "md5": expected[name]} for name in sorted(expected)]


def download_volume(spec, destination, *, journal, identity, opener=None):
    """Durable intent BEFORE request; bounded streamed hashes, never requests locally."""
    p.context()
    if os.environ.get("SPANVER_V7_NEXT_COMMON_STAGE") != "legal-source" or os.environ.get("GITHUB_JOB") != "legal_source":
        raise ValueError("volume transport only in the common legal_source CI job")
    destination = Path(destination)
    if (not re.fullmatch(r"corpus_xml_lite\.(?:zip|z0[1-4])", spec.get("name", ""))
            or spec.get("url") != BASE_URL + spec["name"]
            or not re.fullmatch(r"[0-9a-f]{32}", spec.get("md5", ""))
            or destination.name != spec["name"] or destination.exists() or destination.is_symlink()
            or any(x.is_symlink() for x in destination.parents)):
        raise ValueError("fresh exact allowlisted lite volume destination required")
    p._journal(journal, {**identity, "phase": "intent_before_pinned_volume_request", "volume": spec["name"],
                         "pinned_URL": spec["url"], "upstream_MD5": spec["md5"], "MD5_is_authentication": False})
    opener = urllib.request.build_opener(NoRedirect()) if opener is None else opener
    request = urllib.request.Request(spec["url"], headers={"User-Agent": "Smarty-Chumkov-authorized-TRAIN-source/1", "Accept-Encoding": "identity"})
    md5, sha, size = hashlib.md5(), hashlib.sha256(), 0
    with opener.open(request, timeout=90) as response:
        if response.geturl() != spec["url"] or response.status != 200:
            raise ValueError("one complete unredirected source volume required")
        length = response.headers.get("Content-Length")
        if (length is None or not re.fullmatch(r"[1-9]\d*", length) or int(length) > MAX_VOLUME_BYTES
                or response.headers.get("Content-Encoding", "identity").lower() != "identity"):
            raise ValueError("bounded explicit unencoded source Content-Length required")
        with destination.open("xb") as target:
            os.chmod(destination, 0o600)
            while True:
                block = response.read(CHUNK)
                if not block: break
                size += len(block)
                if size > int(length) or size > MAX_VOLUME_BYTES:
                    raise ValueError("source volume exceeded its declared/resource size")
                target.write(block); sha.update(block); md5.update(block)
            target.flush(); os.fsync(target.fileno())
    if size != int(length) or md5.hexdigest() != spec["md5"]:
        raise ValueError("source volume truncated or upstream MD5 integrity differs; no retry/substitution")
    result = {"name": spec["name"], "bytes": size, "md5": md5.hexdigest(), "sha256": sha.hexdigest(),
              "SHA256_is_observed_at_CI_intake_NOT_upstream_signature": True}
    p._journal(journal, {**identity, "phase": "volume_intake_hashed", **result})
    return result


def archive_members(listing):
    """Parse 7z -slt -ba metadata. Reject alias/link/bomb inputs BEFORE extraction."""
    if not isinstance(listing, str) or len(listing) > 160 * 1024 * 1024:
        raise ValueError("bounded plain archive metadata required")
    entries, seen, total, others = [], set(), 0, []
    blocks = re.split(r"\r?\n\s*\r?\n", listing.strip())
    for block in blocks:
        fields = {}
        for line in block.splitlines():
            if " = " not in line: raise ValueError("unexpected archive-listing syntax")
            key, value = line.split(" = ", 1)
            if key in fields: raise ValueError("ambiguous archive member metadata")
            fields[key] = value
        path = policy.safe_path(fields.get("Path"))
        if path in seen or len(seen) >= p.MAX_XML_FILES + 10000:
            raise ValueError("duplicate/excessive archive paths")
        seen.add(path)
        if (fields.get("Encrypted", "-") != "-" or fields.get("Symbolic Link") is not None
                or fields.get("Hard Link") is not None
                or re.search(r"(?:^|\s)[bclps][-rwxstST]{9}(?:$|\s)", fields.get("Attributes", ""))):
            raise ValueError("encrypted/linked/device source members forbidden")
        if not re.fullmatch(r"\d+", fields.get("Size", "")):
            raise ValueError("explicit original archive member size required")
        size = int(fields["Size"])
        folder = fields.get("Folder") == "+" or fields.get("Attributes", "").startswith("D")
        if folder:
            if size != 0: raise ValueError("nonempty archive directory entry")
            continue
        if not path.lower().endswith(".xml"):
            others.append({"path": path, "reason": "non_XML_other_material_not_extracted"})
            continue
        if not 1 <= size <= p.MAX_XML_BYTES or len(entries) >= p.MAX_XML_FILES:
            raise ValueError("XML source member exceeds registered resource budget")
        total += size
        if total > p.MAX_TOTAL_XML_BYTES:
            raise ValueError("complete XML pool exceeds budget; never silently shrink the source pool")
        entries.append({"path": path, "bytes": size})
    if not entries: raise ValueError("nonempty original XML source archive required")
    return entries, others


def extract_checked(archive, directory, entries, *, listing_file):
    """Only the prevalidated explicit member list; no extractall or wildcard expansion."""
    directory, listing_file = Path(directory), Path(listing_file)
    if directory.exists() or directory.is_symlink() or any(p.is_symlink() for p in directory.parents):
        raise ValueError("fresh regular extraction directory required")
    directory.mkdir(parents=True, exist_ok=False)
    listing_file.write_text("".join(e["path"] + "\n" for e in entries), encoding="utf-8")
    subprocess.run(["7z", "x", "-y", "-bd", "-bso0", "-bsp0", "-spd", "-scsUTF-8", "-o" + str(directory),
                    str(archive), "@" + str(listing_file)], check=True, timeout=2400, stdout=subprocess.DEVNULL)
    actual = {f.relative_to(directory).as_posix() for f in directory.rglob("*") if not f.is_dir() or f.is_symlink()}
    if actual != {e["path"] for e in entries}:
        raise ValueError("extracted members differ from the exact regular XML allowlist")
    for entry in entries:
        path = p.regular(directory / entry["path"])
        if path.stat().st_size != entry["bytes"]: raise ValueError("extracted XML byte size differs")


def source_job(*, root=ROOT, api=p.gh, opener=None, get_blob=None, extract=extract_checked, list_archive=None):
    """One source stage of the common run; no standalone/local CLI authority."""
    root = Path(root)
    amendment, common = p.approved_scope(root=root, api=api, require_manifest=False)
    if os.environ.get("SPANVER_V7_NEXT_COMMON_STAGE") != "legal-source" or os.environ.get("GITHUB_JOB") != "legal_source":
        raise ValueError("source transport is only the registered common legal_source job")
    source = root / p.SOURCE_DIRECTORY
    if source.exists() or source.is_symlink() or any(v.is_symlink() for v in source.parents):
        raise ValueError("fresh one-use source intake, never a favorable source retry")
    source.mkdir(parents=True, exist_ok=False)
    journal = source / "transport-access.jsonl"
    identity = {"schema": "v7-legal-original-source-transport-v1", "provenance": provenance(),
                "common_plan_sha256": sha256(root / p.COMMON_PLAN), "VAL_or_held_to_be_opened": False}
    approval = p.read(root / p.APPROVAL)
    policy.validate_resolution(approval, p.read(root / p.LICENSE_RESOLUTION), p.read(root / p.EXCLUSIONS),
                               approval_sha256=sha256(root / p.APPROVAL))
    metadata = {}
    for name in sorted(approval["metadata_files"]):
        p._journal(journal, {**identity, "phase": "intent_before_pinned_metadata_blob", "path": name})
        metadata[name] = pinned_metadata(name, approval, get_blob=get_blob)
        (source / name).write_bytes(metadata[name])  # attribution/transport evidence only; never a training row
    contracts = volume_contract(metadata["data.txt"], metadata["md5sum.txt"], approval)
    volumes_dir = source / "volumes"; volumes_dir.mkdir()
    volumes = []; total = 0
    for spec in contracts:
        volume = download_volume(spec, volumes_dir / spec["name"], journal=journal, identity=identity, opener=opener)
        total += volume["bytes"]
        if total > MAX_VOLUMES_BYTES: raise ValueError("complete lite volumes exceed resource budget")
        volumes.append(volume)
    archive = volumes_dir / "corpus_xml_lite.zip"
    p._journal(journal, {**identity, "phase": "intent_before_archive_metadata_read", "volumes_sha256": {e["name"]: e["sha256"] for e in volumes}})
    if list_archive is None:
        listing = subprocess.check_output(["7z", "l", "-slt", "-ba", str(archive)], timeout=180).decode("utf-8")
    else:
        listing = list_archive(archive)
    entries, others = archive_members(listing)
    (source / "archive-listing.txt").write_text(listing, encoding="utf-8")
    needed = sum(e["bytes"] for e in entries)
    if shutil.disk_usage(source).free < needed + 1024**3:
        raise ValueError("insufficient disk for the COMPLETE source pool; no unregistered subset")
    p._journal(journal, {**identity, "phase": "validated_archive_members_before_extraction", "XML_files": len(entries),
                         "XML_bytes": needed, "non_XML_members_not_extracted": len(others)})
    # Retain exact source paths underneath xml/, avoiding transport metadata collisions.
    xml_dir = source / "xml"
    extract(archive, xml_dir, entries, listing_file=source / "explicit-XML-member-list.txt")
    actual_entries = []
    for entry in entries:
        rel = "xml/" + entry["path"]
        p._journal(journal, {**identity, "phase": "intent_before_extracted_XML_hash", "path": rel})
        path = p.regular(source / rel)
        if path.stat().st_size != entry["bytes"]: raise ValueError("source XML changed after checked extraction")
        actual_entries.append({"path": rel, "bytes": entry["bytes"], "sha256": sha256(path)})
    manifest = {"schema": "v7-ruslawod-original-source-packet-v1", "provenance": provenance(),
        "source_repository": policy.SOURCE, "source_revision": policy.REVISION,
        "source_approval_sha256": sha256(root / p.APPROVAL),
        "legal_license_resolution_sha256": common["legal_license_resolution_sha256"],
        "common_plan_sha256": sha256(root / p.COMMON_PLAN),
        "upstream_lite_volumes_sha256": {e["name"]: e["sha256"] for e in volumes},
        "volumes": volumes, "xml_files": sorted(actual_entries, key=lambda e: e["path"]),
        "non_XML_members_not_extracted": others,
        "metadata_MD5_is_NOT_cryptographic_source_authentication": True,
        "observed_SHA256_sealed_before_XML_parsing": True,
        "source_XML_parsed": False, "model_fitting_performed": False, "VAL_or_held_opened": False}
    write_json(root / p.SOURCE_MANIFEST, manifest)
    seal = {"schema": SEAL_SPEC["schema"], "provenance": provenance(), "producer_job": "legal_source",
            "common_plan_sha256": sha256(root / p.COMMON_PLAN), "manifest_path": p.SOURCE_MANIFEST,
            "manifest_sha256": sha256(root / p.SOURCE_MANIFEST), "XML_parsing_started": False,
            "volume_count": len(volumes), "XML_files": len(entries), "transport_journal_sha256": sha256(journal)}
    write_json(root / SEAL, seal)
    p._journal(journal, {**identity, "phase": "manifest_sealed_before_XML_parsing", "seal_sha256": sha256(root / SEAL),
                         "source_manifest_sha256": seal["manifest_sha256"]})
    return seal


if __name__ == "__main__":
    raise SystemExit("Use the sealed common-wave entry point; no standalone source command is authorized.")
