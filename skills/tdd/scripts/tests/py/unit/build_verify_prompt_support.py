"""Helpers the test_build_verify_prompt*.py files share: the usage line, the closing contract, the spec, git's tree."""
import os

import pytest

USAGE = (b"usage: build-verify-prompt.sh [--step '<STEP>'] [--fast-cmd '<CMD>'] [--supersede-base <sha>|--frozen-edit <sha>] [--branch-base <sha>] [--step-green <sha>] <phase> <issue-spec-file> <test-path> [<target-test-id>]"
         b"\n       build-verify-prompt.sh [--step '<STEP>'] --branch-base <sha> pin <issue-spec-file> <test-id>..."
         b"\n       build-verify-prompt.sh --branch-base <sha> test-change <issue-spec-file> <file>::<case>..."
         b"\n       build-verify-prompt.sh --fast-cmd '<CMD>' --branch-base <sha> branch <issue-spec-file>\n")


def every_file_tracked(line, cwd=None, **_):
    """A `git ls-files -z` answer naming every file under the current directory, as if all were tracked."""
    root = cwd or os.getcwd()
    names = [os.path.relpath(os.path.join(top, name), root) for top, _, files in os.walk(root) for name in files]
    return 0, "".join(name + "\0" for name in sorted(names)), ""


@pytest.fixture(autouse=True)
def tracked_tree(fake_processes):
    """The plan phase lists the test files git tracks (#3919); here git answers that every file is tracked."""
    return fake_processes.answers({"git ls-files": every_file_tracked})


CLOSING = b"STUB-CLOSING-CONTRACT\n"


def split_closing(out, fragment=CLOSING):
    tail = fragment.rstrip(b"\n")
    text = out.rstrip(b"\n")
    if text.endswith(tail) and out.count(tail) == 1:
        return text.removesuffix(tail).rstrip(b"\n") + b"\n", True
    return out, False


SPEC_TEXT = 'slugify("Hello & World/Foo") must return "hello-world-foo" — see {ref}\\n done.\n'


TESTPATH = "tests/test_slugify.py"


def make_spec(tmp_path):
    path = tmp_path / "spec.md"
    path.write_bytes(SPEC_TEXT.encode())
    return str(path)
