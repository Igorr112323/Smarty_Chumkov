"""Replace a directory-based delivery with a retained, verifiable rollback.

The checksum manifest must be received through a trusted channel independently
of the candidate tree. Hashes detect changes; they do not authenticate authors.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


class UpdateError(Exception):
    pass


def file_hash(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def manifest(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise UpdateError('delivery root must be a real directory')
    result = {}
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise UpdateError('symbolic links are not supported')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = file_hash(path)
        elif not path.is_dir():
            raise UpdateError('only regular files and directories are supported')
    if not result:
        raise UpdateError('delivery is empty')
    return result


def smoke(root):
    # Functional synthetic smoke, not a sandbox; execute only trusted candidates.
    code = ("import runpy,sys;sys.path.insert(0,sys.argv.pop(1));"
            "sys.argv[0]='spanver';runpy.run_module('spanver',run_name='__main__')")
    env = dict(os.environ, HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', PYTHONUTF8='1')
    # A onefile launcher is not a Python interpreter. The updater must run from
    # outside the directory being replaced, and only after SHA verification.
    binary = Path(root)/'spanver.exe'
    standalone = binary.is_file()
    if getattr(sys, 'frozen', False) and not standalone:
        raise UpdateError('use python -m spanver update for Python directory deliveries')
    command = [str(binary)] if standalone else [sys.executable, '-s', '-B', '-c', code, str(root)]
    if standalone:
        env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    def execute(args):
        try:
            return subprocess.run([*command, *args], cwd=root, env=env, capture_output=True,
                                  encoding='utf-8', timeout=45)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise UpdateError('candidate smoke could not complete') from error
    version = execute(['--version'])
    if version.returncode != 0 or not version.stdout.strip().startswith('spanver '):
        raise UpdateError('candidate version smoke failed')
    sample = 'Завод выпускает детали.'
    checked = execute(['verify', '--answer', sample, '--document', sample])
    try:
        payload = json.loads(checked.stdout)
        ok = checked.returncode == 0 and isinstance(payload['spans'], list) and 0 <= payload['ai_share'] <= 1
    except (ValueError, TypeError, KeyError):
        ok = False
    if not ok:
        raise UpdateError('candidate synthetic verify smoke failed')
    return version.stdout.strip()


def update(current, candidate, checksums):
    current, candidate = Path(current).absolute(), Path(candidate).absolute()
    if current.is_symlink() or candidate.is_symlink():
        raise UpdateError('symlink roots are not allowed')
    current, candidate = current.resolve(), candidate.resolve()
    if current == candidate or current in candidate.parents or candidate in current.parents:
        raise UpdateError('current and candidate must not overlap')
    previous = current.with_name(current.name + '.previous')
    displaced = current.with_name(current.name + '.replaced')
    previous_manifest = current.with_name(current.name + '.previous.sha256.json')
    if previous.exists() or previous.is_symlink() or previous_manifest.exists() or previous_manifest.is_symlink() or displaced.exists() or displaced.is_symlink():
        raise UpdateError('previous/replaced directory already exists; preserve or clear it explicitly')
    original = manifest(current)
    try:
        expected = json.loads(Path(checksums).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise UpdateError('cannot read trusted SHA-256 manifest') from error
    if not isinstance(expected, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in expected.items()):
        raise UpdateError('manifest must be a JSON mapping of paths to hashes')
    # Keep the validated current copy before checking the candidate hashes/smoke.
    backup_stage = Path(tempfile.mkdtemp(prefix='.spanver-backup-', dir=current.parent))
    stage = None
    try:
        shutil.rmtree(backup_stage)
        shutil.copytree(current, backup_stage, symlinks=True)
        if manifest(backup_stage) != original or manifest(current) != original:
            raise UpdateError('current changed while backing up')
        os.rename(backup_stage, previous)
        with previous_manifest.open('x', encoding='utf-8') as handle:
            json.dump(original, handle, sort_keys=True, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        if manifest(candidate) != expected:
            raise UpdateError('candidate SHA-256 or membership mismatch')
        stage = Path(tempfile.mkdtemp(prefix='.spanver-update-', dir=current.parent))
        shutil.rmtree(stage)
        shutil.copytree(candidate, stage, symlinks=True)
        if manifest(stage) != expected:
            raise UpdateError('staged files failed SHA-256 or membership check')
        version = smoke(stage)
        if manifest(stage) != expected:
            raise UpdateError('candidate changed during smoke')
        os.rename(current, displaced)
        try:
            os.rename(stage, current)
        except BaseException:
            os.rename(displaced, current)
            raise
        # Keep displaced as an additional recovery copy; never delete user data.
        return {'updated': True, 'version': version, 'previous': str(previous), 'displaced': str(displaced)}
    finally:
        if backup_stage.exists():
            shutil.rmtree(backup_stage)
        if stage is not None and stage.exists():
            shutil.rmtree(stage)


def rollback(current):
    current = Path(current).absolute()
    if current.is_symlink():
        raise UpdateError('symlink root is not allowed')
    current = current.resolve()
    previous = current.with_name(current.name + '.previous')
    displaced = current.with_name(current.name + '.rollback-replaced')
    if displaced.exists() or displaced.is_symlink():
        raise UpdateError('rollback-replaced exists; preserve or clear it explicitly')
    manifest(current)
    previous_manifest = current.with_name(current.name + '.previous.sha256.json')
    try:
        expected = json.loads(previous_manifest.read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise UpdateError('previous checksum record missing or invalid') from error
    if manifest(previous) != expected:
        raise UpdateError('previous checksum mismatch; refusing rollback')
    os.rename(current, displaced)
    try:
        os.rename(previous, current)
    except BaseException:
        os.rename(displaced, current)
        raise
    return {'rolled_back': True, 'current': str(current), 'replaced': str(displaced)}
