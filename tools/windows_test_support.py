"""Capability detection only for test fixtures which require native symlinks."""
import pytest

@pytest.fixture
def make_test_link():
    """Skip only the specific Windows missing-privilege condition."""
    def link_to(link, target):
        try:
            link.symlink_to(target)
        except OSError as error:
            if getattr(error, "winerror", None) == 1314:
                pytest.skip("Windows account cannot create symbolic links (1314)")
            raise
    return link_to
