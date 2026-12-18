"""Synthetic guarded-reader demonstration, NOT a HELD scorer or readiness claim.

The guard covers CPython builtins.open, io.open/Path.open and os.open. It is not
an OS sandbox and is not installed around the model pipeline in this fixture.
"""
import builtins
import io
import json
import os
from pathlib import Path

class AccessAbort(PermissionError):
    pass

class Journal:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    def record(self, kind, path):
        os.write(self.fd, (json.dumps({'event': kind, 'path': str(path)}, ensure_ascii=True)+'\n').encode())
        os.fsync(self.fd)
    def close(self):
        os.close(self.fd)

class Canary:
    def __init__(self, allow, deny, journal):
        self.allow = {str(Path(p).resolve()) for p in allow}
        self.deny = {str(Path(p).resolve()) for p in deny}
        if not self.allow or self.allow & self.deny: raise ValueError('nonempty disjoint paths required')
        self.journal = journal
        self.opened = set()
    def check(self, path):
        if isinstance(path, int):
            self.journal.record('ABORT-fd', '<fd>'); raise AccessAbort('descriptor not allowed')
        p = str(Path(os.fsdecode(os.fspath(path))).resolve())
        if p in self.deny:
            self.journal.record('ABORT-denylist', p); raise AccessAbort('denylist')
        if p not in self.allow:
            self.journal.record('ABORT-outside-allowlist', p); raise AccessAbort('outside allowlist')
        self.journal.record('open-allowed', p); self.opened.add(p)
    def __enter__(self):
        self.builtin_open, self.io_open, self.os_open = builtins.open, io.open, os.open
        def guarded(file, mode='r', *args, **kwargs):
            if any(c in mode for c in 'wax+'):
                self.journal.record('ABORT-write', '<write>'); raise AccessAbort('read only')
            self.check(file); return self.builtin_open(file, mode, *args, **kwargs)
        def guarded_io(file, mode='r', *args, **kwargs):
            if any(c in mode for c in 'wax+'):
                self.journal.record('ABORT-write', '<write>'); raise AccessAbort('read only')
            self.check(file); return self.io_open(file, mode, *args, **kwargs)
        def guarded_os(path, flags, mode=0o777, *, dir_fd=None):
            if dir_fd is not None or flags & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
                self.journal.record('ABORT-os-flags', '<flags>'); raise AccessAbort('flags/dir_fd not allowed')
            self.check(path); return self.os_open(path, flags, mode)
        builtins.open, io.open, os.open = guarded, guarded_io, guarded_os
        return self
    def __exit__(self, *exc):
        builtins.open, io.open, os.open = self.builtin_open, self.io_open, self.os_open


def main():
    root=Path(__file__).resolve().parent.parent
    fixture=(root/'tests/fixtures/p42-public-held.jsonl').resolve()
    # A nonexistent name only. No validation file is created, opened or read.
    denied=(root/'tests/fixtures/p42-VAL-denied.jsonl').resolve()
    journal=Journal(root/'out/p42-fixture/access.jsonl')
    try:
        with Canary([fixture], [denied], journal) as guard:
            try: builtins.open(denied, 'r')
            except AccessAbort: pass
            else: raise AssertionError('deny canary failed')
            try: os.open(denied, os.O_RDONLY)
            except AccessAbort: pass
            else: raise AssertionError('os deny canary failed')
            try: Path(str(denied)+'.other').read_text()
            except AccessAbort: pass
            else: raise AssertionError('outside path canary failed')
            with builtins.open(fixture, encoding='utf-8') as handle: rows=[json.loads(line) for line in handle if line.strip()]
            assert len(rows)==1 and rows[0]['pair_id']=='public-example-1'
            assert guard.opened == guard.allow
            journal.record('dry-run-allowlist-exact', fixture)
    finally: journal.close()
    print('fixture canary and fixture allowlist exact; HELD pipeline NOT ready')

if __name__ == '__main__': main()
