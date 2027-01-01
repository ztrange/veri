import pytest
from test_direct_git_init import FILES_RUNNING_GIT_INIT, _files_running_git_init
from test_local_git_helpers import FILES_WITH_A_LOCAL_GIT_HELPER, _files_defining_a_local_git_helper
from test_local_process_fakes import FILES_WITH_A_LOCAL_PROCESS_FAKE, _files_installing_a_local_process_fake
from test_local_repo_builders import (
    FILES_WITH_A_LOCAL_REPO_BUILDER,
    LOCAL_BUILDERS,
    _files_defining_a_local_repo_builder,
)
from test_local_stub_scripts import FILES_WITH_AN_INLINE_STUB, _files_holding_an_inline_stub
from test_skill_sections_unused import MODULE, PY_TESTS, unused_public_helpers

import fast_tier_guard
from conftest import SCRIPTS
from test_fast_tier_guard import _misplaced


def _broken(found, listed, unlisted_says, gone_says):
    unlisted = [path for path in found if path not in listed]
    gone = [path for path in listed if path not in found]
    return ([f"{unlisted} {unlisted_says}"] if unlisted else []) + ([f"{gone} {gone_says}"] if gone else [])


def _fast_tier_offences(indexed):
    try:
        return fast_tier_guard.offences(SCRIPTS / "tests" / "py" / "unit", fast_tier_guard.EXEMPTIONS, indexed)
    except ValueError as refused:
        return [str(refused)]


def _unused_helper_offences(indexed):
    unused = unused_public_helpers(MODULE, PY_TESTS, indexed)
    return [f"skill_sections.py has unused public helpers: {unused}"] if unused else []


@pytest.mark.tree_audit("skills/tdd/scripts/tests/py")
def test_the_real_test_files_obey_every_shared_rule(tests_py_index):
    broken = [
        *_broken(
            _files_holding_an_inline_stub(tests_py_index), FILES_WITH_AN_INLINE_STUB,
            "write their own #!/bin/sh stub: use stub_script.write_stub(path, body) instead. "
            "FILES_WITH_AN_INLINE_STUB only shrinks, never add to it",
            "no longer hold an inline #!/bin/sh stub: remove them from FILES_WITH_AN_INLINE_STUB"),
        *_broken(
            _files_running_git_init(tests_py_index), FILES_RUNNING_GIT_INIT,
            "run git init directly: build the repository with repo_builder.new_repo instead. "
            "FILES_RUNNING_GIT_INIT only shrinks, never add to it",
            "no longer run git init directly: remove them from FILES_RUNNING_GIT_INIT"),
        *_broken(
            _files_installing_a_local_process_fake(tests_py_index), FILES_WITH_A_LOCAL_PROCESS_FAKE,
            "install their own fake on subprocess: use fake_processes.answers instead. "
            "FILES_WITH_A_LOCAL_PROCESS_FAKE only shrinks, never add to it",
            "no longer install a fake on subprocess: remove them from FILES_WITH_A_LOCAL_PROCESS_FAKE"),
        *_broken(
            _files_defining_a_local_git_helper(tests_py_index), FILES_WITH_A_LOCAL_GIT_HELPER,
            "define their own module-level git or _git: use repo_builder.git instead. "
            "FILES_WITH_A_LOCAL_GIT_HELPER only shrinks, never add to it",
            "no longer define a module-level git helper: remove them from FILES_WITH_A_LOCAL_GIT_HELPER"),
        *_broken(
            _files_defining_a_local_repo_builder(tests_py_index), FILES_WITH_A_LOCAL_REPO_BUILDER,
            f"define their own {', '.join(LOCAL_BUILDERS)}: build repositories with repo_builder's new_repo and "
            "commit_all instead. FILES_WITH_A_LOCAL_REPO_BUILDER only shrinks, never add to it",
            "no longer define a local repo builder: remove them from FILES_WITH_A_LOCAL_REPO_BUILDER"),
        *_fast_tier_offences(tests_py_index),
        *_misplaced(SCRIPTS / "tests" / "py", tests_py_index),
        *_unused_helper_offences(tests_py_index),
    ]

    assert not broken, "\n".join(broken)
