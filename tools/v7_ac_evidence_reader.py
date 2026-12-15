# SPDX-License-Identifier: MIT
"""P1A diagnostic-only, stdlib, source-bound selective ZIP reader.

Never calls the production transport or parses a handoff manifest. Only listed
A/C payloads may reach ZipFile.open. Network imports are confined to explicit
online functions; importing this module performs no IO. Errors are fixed enums,
not exception strings which might contain signed URLs or corpus values.
"""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tempfile
import zipfile

REPOSITORY = 'Igorr112323/Smarty_Chumkov'
BRANCH = 'arena/a09b0669-smarty-chumkov'
W7_RUN = 49262227885
W8_RUN = 49266076106
W7_SHA = '749166a9ae0a29ca1f3b2ee45af86a45306c3669'
W8_SHA = 'd1d5a1c303bad4e02bbd9ac28a6f8595116880ad'
W7_REQUIRED = (
    'A-inner-matrix.npz', 'A-pair-order.json',
    'A-hard-positive-and-competitor-design.json',
    'own-C/C-row-order.json', 'own-C/C-answer-gate-and-empty-counts.npz',
    *('own-C/calibration/' + source + '/' + name
      for source in ('ranker', 'frozen')
      for name in ('C-counts.npz', 'C-grid.json', 'C-row-order.json')),
    *('own-C/' + source + '/' + name
      for source in ('pairwise-localization', 'frozen-plus-clean-gate')
      for name in ('C-expanded-totals-and-masks.npz', 'C-grid.json')),
    'own-C/C-selected-policies.json', 'C-selected-policies.json',
    'own-C/C-grid-bindings.json',
)
W8_REQUIRED = tuple('folds/' + str(fold) + '/' + name for fold in range(5)
                    for name in ('C-all-gate-seven-counts.npz', 'C-order.json',
                                 'C-gate-grid.json', 'C-policy.json',
                                 'original-frozen-policy.json'))
ALLOWED = frozenset((*W7_REQUIRED, *W8_REQUIRED))
# Fixed before real access. Central-directory limits cover forbidden entries too.
MAX_ZIP = 64 * 1024**2
MAX_ENTRIES = 4096
MAX_MEMBER = 64 * 1024**2
MAX_TOTAL = 256 * 1024**2
MAX_RATIO = 1000
CHUNK = 1024 * 1024


class ProtocolError(ValueError):
    """Fixed diagnostic code only; never interpolate archive content."""


class AccessBlocked(RuntimeError):
    def __init__(self, code, exit_code=None, detail_sha256=None):
        super().__init__(code)
        self.code = code
        self.exit_code = exit_code
        self.detail_sha256 = detail_sha256


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def file_sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(CHUNK), b''):
            h.update(block)
    return h.hexdigest()


def strict_json(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            if key in result:
                raise ProtocolError('duplicate_json_key')
            result[key] = value
        return result
    def invalid(_):
        raise ProtocolError('nonfinite_json')
    try:
        return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)
    except (UnicodeError, json.JSONDecodeError):
        raise ProtocolError('invalid_json') from None


@dataclass(frozen=True)
class Binding:
    run: int
    head: str
    artifact_id: int
    name: str
    size: int
    digest: str

    def check(self, actual):
        if type(actual) is not dict or type(actual.get('workflow_run')) is not dict:
            raise ProtocolError('artifact_binding_mismatch')
        run = actual['workflow_run']
        if (any(actual.get(k) != v for k, v in
                (('id', self.artifact_id), ('name', self.name),
                 ('size_in_bytes', self.size), ('digest', 'sha256:' + self.digest)))
                or actual.get('expired') is not False or run.get('id') != self.run
                or run.get('head_sha') != self.head or run.get('head_branch') != BRANCH
                or not 0 < self.size <= MAX_ZIP
                or len(self.digest) != 64 or set(self.digest) - set('0123456789abcdef')):
            raise ProtocolError('artifact_binding_mismatch')


@contextmanager
def private_area():
    """No cache or workspace raw payloads; cleanup failure is terminal."""
    area = tempfile.TemporaryDirectory(prefix='p1a-ac-private-')
    path = Path(area.name)
    os.chmod(path, 0o700)
    try:
        if stat.S_IMODE(path.stat().st_mode) != 0o700:
            raise ProtocolError('private_directory_permissions')
        yield path
    finally:
        try:
            area.cleanup()
            if path.exists():
                raise OSError
        except OSError:
            raise ProtocolError('cleanup_failed') from None


def _name(info):
    raw = info.filename
    name = raw[:-1] if info.is_dir() else raw
    parts = name.split('/')
    mode = info.external_attr >> 16
    if (not name or '\\' in raw or '\x00' in raw or info.orig_filename != raw
            or PurePosixPath(name).is_absolute() or ':' in parts[0]
            or any(p in ('', '.', '..') for p in parts)
            or stat.S_IFMT(mode) not in (0, stat.S_IFREG, stat.S_IFDIR)
            or (stat.S_IFMT(mode) == stat.S_IFDIR) != info.is_dir()
               and stat.S_IFMT(mode) != 0
            or info.flag_bits & (1 | 64)
            or info.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
            or not 0 <= info.file_size <= MAX_MEMBER
            or info.file_size > MAX_RATIO * max(1, info.compress_size)):
        raise ProtocolError('unsafe_zip_entry')
    return name


def resolve(packet, required):
    required = tuple(required)
    if (not required or len(set(required)) != len(required)
            or not set(required) <= ALLOWED):
        raise ProtocolError('non_allowlisted_request')
    entries = packet.infolist()
    if not entries or len(entries) > MAX_ENTRIES:
        raise ProtocolError('zip_entry_limit')
    names = {}; total = 0
    for info in entries:
        name = _name(info)
        if name in names:
            raise ProtocolError('duplicate_zip_entry')
        names[name] = info
        total += info.file_size
        if total > MAX_TOTAL:
            raise ProtocolError('zip_total_limit')
    for name in names:
        for parent in PurePosixPath(name).parents:
            key = str(parent)
            if key in names and not names[key].is_dir():
                raise ProtocolError('zip_file_directory_collision')
    # Optional ONE wrapper component. A second full/partial alias is ambiguous,
    # including an extra copy of only one allowlisted member.
    reserved = {r.split('/')[0] for r in required if '/' in r}
    prefixes = {''} | {name.split('/')[0] + '/' for name in names
                       if '/' in name and name.split('/')[0] not in reserved}
    hits = {p: {r: names[p+r] for r in required
                if p+r in names and not names[p+r].is_dir()} for p in prefixes}
    full = [p for p, matched in hits.items() if len(matched) == len(required)]
    if len(full) != 1:
        raise ProtocolError('missing_or_ambiguous_member')
    prefix = full[0]
    if any(matched for p, matched in hits.items() if p != prefix):
        raise ProtocolError('ambiguous_member_alias')
    if prefix and any(not name.startswith(prefix) and name != prefix[:-1]
                      for name in names):
        raise ProtocolError('ambiguous_wrapper')
    return hits[prefix]


def select_members(archive, required, expected=None):
    """Only exact allowlisted ZipInfos are opened. Never extract/testzip."""
    expected = expected or {}
    if not set(expected) <= set(required):
        raise ProtocolError('unexpected_member_digest')
    result = {}; records = []
    try:
        with zipfile.ZipFile(archive) as packet:
            resolved = resolve(packet, required)
            for name in sorted(resolved):
                info = resolved[name]
                with packet.open(info, 'r') as stream:
                    raw = stream.read(info.file_size + 1)
                if len(raw) != info.file_size:
                    raise ProtocolError('member_size_mismatch')
                digest = sha(raw)
                if name in expected and digest != expected[name]:
                    raise ProtocolError('member_digest_mismatch')
                result[name] = raw
                records.append({'member': name, 'bytes': len(raw), 'sha256': digest,
                                'published_digest_verified': name in expected})
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError):
        raise ProtocolError('invalid_zip_payload') from None
    return result, records


def gh_json(endpoint):
    """Authenticated read-only metadata. No auth material or raw errors escape."""
    import subprocess
    try:
        p = subprocess.run(['gh', 'api', 'repos/' + REPOSITORY + '/' + endpoint],
                           capture_output=True, timeout=90, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise AccessBlocked('authenticated_metadata_transport_failed') from None
    if p.returncode:
        raise AccessBlocked('authenticated_metadata_api_failed', p.returncode, sha(p.stderr))
    return strict_json(p.stdout)


def gh_zip(binding, target):
    import subprocess
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, 'wb') as handle:
            p = subprocess.run(['gh', 'api', 'repos/' + REPOSITORY +
                                '/actions/artifacts/' + str(binding.artifact_id) + '/zip'],
                               stdout=handle, stderr=subprocess.PIPE, timeout=180, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise AccessBlocked('authenticated_zip_transport_failed') from None
    if p.returncode:
        lower = p.stderr.lower()
        code = ('authenticated_zip_tls_eof' if b'eof' in lower else
                'authenticated_zip_api_failed')
        raise AccessBlocked(code, p.returncode, sha(p.stderr))


def rest_redirect_zip(binding, target):
    """Authenticated Location-only request, then one direct signed GET.

    No browser/proxy/anonymous endpoint, no token forwarded to artifact storage,
    no signed location in error text or output, and no alternate artifact.
    """
    import subprocess
    import urllib.error
    import urllib.parse
    import urllib.request
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    opener = urllib.request.build_opener(NoRedirect())
    token = ''
    try:
        auth = subprocess.run(['gh', 'auth', 'token'], capture_output=True,
                              timeout=30, check=False)
        if auth.returncode:
            raise AccessBlocked('authentication_unavailable', auth.returncode)
        token = str(auth.stdout, 'utf-8').strip()
        del auth
        if not token:
            raise AccessBlocked('authentication_unavailable')
        request = urllib.request.Request('https://api.github.com/repos/' + REPOSITORY +
            '/actions/artifacts/' + str(binding.artifact_id) + '/zip',
            headers={'Authorization': 'Bearer ' + token,
                     'Accept': 'application/vnd.github+json', 'User-Agent': 'P1A-selective-reader'})
        try:
            response = opener.open(request, timeout=90)
        except urllib.error.HTTPError as error:
            if error.code != 302:
                raise AccessBlocked('authenticated_redirect_api_failed', error.code) from None
            response = error
        with response:
            if response.code != 302:
                raise AccessBlocked('authenticated_redirect_missing')
            location = response.headers.get('Location', '')
        del request
        token = ''
        parts = urllib.parse.urlsplit(location)
        host = parts.hostname or ''
        if (parts.scheme != 'https' or parts.username or parts.password or parts.fragment
                or not (host.endswith('.blob.core.windows.net') or
                        host.endswith('.actions.githubusercontent.com'))):
            raise ProtocolError('unexpected_authenticated_redirect')
        # Deliberately no Authorization header on the signed storage request.
        direct = urllib.request.Request(location, headers={'User-Agent': 'P1A-selective-reader'})
        with opener.open(direct, timeout=120) as stream:
            if stream.code != 200:
                raise AccessBlocked('authenticated_redirect_download_failed', stream.code)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'wb') as handle:
                remaining = binding.size + 1
                while remaining:
                    block = stream.read(min(CHUNK, remaining))
                    if not block:
                        break
                    handle.write(block)
                    remaining -= len(block)
    except (OSError, subprocess.TimeoutExpired, urllib.error.URLError) as error:
        # Do not stringify error: its URL can contain signed access parameters.
        reason = getattr(error, 'reason', error)
        code = ('authenticated_redirect_tls_eof' if 'EOF' in type(reason).__name__.upper()
                else 'authenticated_redirect_transport_failed')
        raise AccessBlocked(code) from None
    finally:
        token = ''


def read_bound(binding, required, expected=None, *, metadata=None, downloader=None):
    """Verify API binding, outer size/hash BEFORE any member payload is opened."""
    actual = gh_json('actions/artifacts/' + str(binding.artifact_id)) if metadata is None else metadata
    binding.check(actual)
    downloader = gh_zip if downloader is None else downloader
    with private_area() as directory:
        archive = directory / 'packet.zip'
        downloader(binding, archive)
        if (archive.is_symlink() or not archive.is_file() or archive.stat().st_nlink != 1
                or stat.S_IMODE(archive.stat().st_mode) != 0o600):
            raise ProtocolError('private_archive_permissions')
        if archive.stat().st_size != binding.size or file_sha(archive) != binding.digest:
            raise ProtocolError('outer_zip_digest_or_size_mismatch')
        selected, records = select_members(archive, required, expected)
    # Return only after guaranteed successful cleanup, never an archive/cache path.
    return selected, records
