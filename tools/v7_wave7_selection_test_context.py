# SPDX-License-Identifier: MIT
"""Explicit pytest-only selection of the separately registered fixture revision.

The actual fix is the one-line SHA alignment in each authored fixture helper.
This plugin does NOT alter provenance(), provenance_check(), environment SHAs,
source validators or scientific code. It points the old plan-loading test helper
at the NEW plan with the two explicitly revised fixture hashes. Real scientific
entry points never import this plugin.
"""


def pytest_configure(config):
    from tools import v7_wave7_selection as science
    from tools import v7_wave7_selection_continue as continuation
    continuation.validate(continuation.a.read(continuation.ROOT / continuation.PLAN))
    science.PLAN = continuation.PLAN


def pytest_report_header(config):
    return 'WAVE7 authored fixture revision: explicit new plan; real provenance enforcement unchanged'
