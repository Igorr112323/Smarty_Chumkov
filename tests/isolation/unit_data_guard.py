"""Fail-closed accidental corpus access guard for the unit-test Python tree.

Not an OS sandbox: native extensions/processes and already-open descriptors are
outside the boundary. This is deliberately independent of acceptance env flags;
unit tests may authorize only their temporary synthetic protected fixtures.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOOTSTRAP = Path(__file__).resolve().parent
NO_SITE_PREFIX = "import sitecustomize; "
_INSTALLED = False


def forbidden_path(value, *, root=ROOT):
    if isinstance(value, int):  # e.g. fdopen on an already-open stdio descriptor
        return False
    try:
        path = Path(os.fsdecode(value))
    except (TypeError, ValueError):
        return False  # Let the underlying open report an invalid path.
    try:
        candidates = (Path(os.path.abspath(path)), path.resolve())
    except (OSError, RuntimeError) as error:
        raise PermissionError("unit-data-guard: cannot establish the corpus path boundary") from error
    root = Path(root).resolve()
    for candidate in candidates:
        try:
            relative = candidate.relative_to(root)
        except ValueError:
            continue
        if not relative.parts:
            continue
        if relative.parts[0] in {"Dataset", "artifacts"}:
            return True
        if relative.parts[0] in {"out", "tmp"} and relative.suffix.lower() in {".jsonl", ".parquet", ".csv", ".tsv"}:
            return True
    return False


def _windows_arguments(line):
    """Recover canonical argv from the Windows subprocess audit event."""
    import ctypes
    import subprocess
    if not line or '\0' in line:
        raise PermissionError("unit-data-guard: empty or invalid command")
    split = ctypes.WinDLL("shell32").CommandLineToArgvW
    split.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    split.restype = ctypes.POINTER(ctypes.c_wchar_p)
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    free.restype = ctypes.c_void_p
    count = ctypes.c_int()
    raw = split(line, ctypes.byref(count))
    if not raw:
        raise PermissionError("unit-data-guard: cannot parse child command")
    try:
        args = raw[:count.value]
    finally:
        free(raw)
    if not args or not args[0] or subprocess.list2cmdline(args) != line:
        raise PermissionError("unit-data-guard: noncanonical Windows command")
    return args


def _check_python_child(executable, argv, cwd, environment):
    # On Windows, Popen audits the serialized CreateProcess command and may
    # omit lpApplicationName even when the caller passed an explicit list.
    if os.name == "nt" and isinstance(argv, str):
        argv = _windows_arguments(argv)
        if executable is None:
            executable = argv[0]
    if executable is None:
        raise PermissionError("unit-data-guard: missing executable")
    name = Path(os.fsdecode(executable)).name.lower()
    if not (name.startswith(("python", "pypy")) or Path(executable).resolve() == Path(sys.executable).resolve()):
        # Native processes are not instrumented by a Python audit hook.
        return
    env = os.environ if environment is None else environment
    search = env.get("PYTHONPATH", "").split(os.pathsep)
    if not search or search[0] != str(BOOTSTRAP):
        raise PermissionError("unit-data-guard: Python child must inherit the corpus guard PYTHONPATH")
    if not isinstance(argv, (tuple, list)):
        raise PermissionError("unit-data-guard: Python child arguments must be explicit")
    argv = [os.fsdecode(argument) for argument in argv]
    options = []
    for argument in argv[1:]:
        if argument in {"-c", "-m", "--"} or not argument.startswith("-"):
            break
        # An explicit small option set avoids overlooking -I/-E hidden after
        # e.g. an option with a separate value. Extend only with guard tests.
        if argument not in {"-B", "-b", "-bb", "-d", "-O", "-OO", "-q", "-s", "-u", "-v", "-vv", "-S"}:
            raise PermissionError("unit-data-guard: unsupported or guard-disabling Python child option")
        options.append(argument)
    if "-S" in options:
        code_index = argv.index("-c") + 1 if "-c" in argv else len(argv)
        if code_index >= len(argv) or not argv[code_index].startswith(NO_SITE_PREFIX):
            raise PermissionError("unit-data-guard: -S child requires an explicit guard bootstrap")


def _audit(event, arguments):
    if event == "open":
        # Pytest cleanup opens directory handles relative to dir_fd. The open
        # audit event omits dir_fd; treating such a basename as relative to cwd
        # would wrongly reject temporary synthetic artifacts/ directories.
        # O_DIRECTORY cannot open a regular corpus file for content reads.
        directory_flag = getattr(os, "O_DIRECTORY", 0)
        is_directory_handle = directory_flag and arguments[2] & directory_flag
        if not is_directory_handle and forbidden_path(arguments[0]):
            raise PermissionError("unit-data-guard: repository corpus access is forbidden in unit tests")
    if event == "subprocess.Popen":
        _check_python_child(*arguments)


def install():
    global _INSTALLED
    if not _INSTALLED:
        sys.addaudithook(_audit)
        _INSTALLED = True
