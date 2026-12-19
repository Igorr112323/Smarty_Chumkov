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


def _check_python_child(executable, argv, cwd, environment):
    if os.name == "nt" and isinstance(argv,str):
        # On Windows subprocess audits the CreateProcess command line. Parse
        # its quoting rules before checking the interpreter and its flags.
        import ctypes
        from ctypes import wintypes
        parse = ctypes.windll.shell32.CommandLineToArgvW
        parse.argtypes = [wintypes.LPCWSTR,ctypes.POINTER(ctypes.c_int)]
        parse.restype = ctypes.POINTER(wintypes.LPWSTR)
        size = ctypes.c_int()
        ptr = parse(argv,ctypes.byref(size))
        if not ptr:
            raise PermissionError("unit-data-guard: unreadable child command line")
        try:
            argv = ptr[:size.value]
        finally:
            free = ctypes.windll.kernel32.LocalFree
            free.argtypes = [wintypes.HLOCAL]
            free.restype = wintypes.HLOCAL
            free(ptr)
        if not argv:
            raise PermissionError("unit-data-guard: child program required")
        executable = executable or argv[0]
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
