"""Authored utility errors; no real traceback/network/archive/source access."""
from tools.v7_wave6_archive_diagnostic import utility_codes


def test_known_utility_class_return_status_and_fixed_error_enum_only():
    trace=b"subprocess.CalledProcessError: Command '['7z', 'l', '-slt', '-ba', 'PRIVATE_PATH']' returned non-zero exit status 2.\n"
    result=utility_codes(trace,b'ERROR: Headers Error\nPrivate archive member contents not copied\n')
    assert result['known_exception_class']=='subprocess.CalledProcessError'
    assert result['known_executable']=='7z' and result['known_exit_status']==2
    assert result['known_utility_error_codes']==['archive_headers_error']
    assert 'PRIVATE_PATH' not in str(result) and 'contents' not in str(result)


def test_unknown_utility_output_is_not_public_plaintext():
    result=utility_codes(b'UnknownError: PRIVATE TEXT\n',b'UNKNOWN PRIVATE ARCHIVE DATA')
    assert result['known_exception_class'] is None and result['known_utility_error_codes']==[]
    assert 'PRIVATE' not in str(result) and not result['raw_trace_or_log_published']


def test_missing_executable_is_distinct_from_source_or_QC_failure():
    result=utility_codes(b"FileNotFoundError: [Errno 2] No such file or directory: '7z'\n",b'')
    assert result['known_exception_class']=='FileNotFoundError' and result['known_exit_status'] is None
