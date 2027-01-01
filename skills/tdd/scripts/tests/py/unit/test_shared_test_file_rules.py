import pytest
from test_local_stub_scripts import FILES_WITH_AN_INLINE_STUB, _files_holding_an_inline_stub


@pytest.mark.tree_audit("skills/tdd/scripts/tests/py")
def test_the_real_test_files_obey_every_shared_rule(tests_py_index):
    found = _files_holding_an_inline_stub(tests_py_index)
    unlisted = [path for path in found if path not in FILES_WITH_AN_INLINE_STUB]
    gone = [path for path in FILES_WITH_AN_INLINE_STUB if path not in found]

    broken = []
    if unlisted:
        broken.append(
            f"{unlisted} write their own #!/bin/sh stub: use stub_script.write_stub(path, body) instead. "
            f"FILES_WITH_AN_INLINE_STUB only shrinks, never add to it")
    if gone:
        broken.append(f"{gone} no longer hold an inline #!/bin/sh stub: remove them from FILES_WITH_AN_INLINE_STUB")

    assert not broken, "\n".join(broken)
