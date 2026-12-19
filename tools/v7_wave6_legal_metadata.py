# SPDX-License-Identifier: MIT
"""INERT successor repair for exact approved RusLawOD checksum metadata.

Not imported/activated by run49164061914 or its sealed202-file snapshot. No IO,
CLI, source substitution or new execution authority. A future missing-only
common-wave continuation must register this adapter before using it, retaining
all already completed science. Never edit the running/old source or its pins.

The original authenticated md5sum.txt uses BSD `MD5(name)= hash`, not GNU
`hash  name`. Authenticate the ORIGINAL bytes first, then parse an explicit
in-memory representation. Raw source files/notices/manifests are not rewritten;
only the frozen five-lite-volume contract receives canonical checksum fields.
MD5 remains an integrity datum, never cryptographic payload authentication.
"""
import hashlib
import re

from tools import v7_legal_transport as original

FROZEN_VOLUME_CONTRACT = original.volume_contract
BSD = re.compile(r"MD5\(([^/\\\s()]+)\)= ([0-9a-f]{32})")
GNU = re.compile(r"([0-9a-f]{32})[ \t]+\*?([^/\\\s]+)")


def volume_contract(data_raw, md5_raw, approval):
    """Pure metadata adapter; source-job/CI authorization is NOT supplied here."""
    for name, raw in (("data.txt", data_raw), ("md5sum.txt", md5_raw)):
        spec = approval["metadata_files"][name]
        if (type(raw) is not bytes or len(raw) != spec["bytes"]
                or hashlib.sha256(raw).hexdigest() != spec["sha256"]):
            raise ValueError("exact approved ORIGINAL checksum/URL metadata bytes required before parsing")
    rows, seen = [], set()
    for line in md5_raw.decode("utf-8-sig").splitlines():
        bsd, gnu = BSD.fullmatch(line), GNU.fullmatch(line)
        if bsd:
            name, checksum = bsd[1], bsd[2]
        elif gnu:
            checksum, name = gnu[1], gnu[2]
        else:
            raise ValueError("only explicit original BSD-MD5 or GNU-md5sum metadata syntax allowed")
        if name in seen:
            raise ValueError("duplicate checksum filename rejected, including equal BSD/GNU duplicates")
        seen.add(name); rows.append(checksum + "  " + name)
    # The original function still enforces every exact approved lite filename,
    # URL occurrence and checksum, and never returns full-corpus URLs. No raw
    # manifest or approved metadata byte identity is replaced by these fields.
    return FROZEN_VOLUME_CONTRACT(data_raw, ("\n".join(rows) + "\n").encode(), approval)
