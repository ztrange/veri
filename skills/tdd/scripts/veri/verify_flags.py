"""The command-line flags run-verdict.sh, verify.sh and build-verify-prompt.sh share: which take a value."""

VALUE_FLAGS = ("--step", "--fast-cmd", "--supersede-base", "--branch-base", "--step-green", "--frozen-edit")


def takes_a_value(word):
    return word in VALUE_FLAGS


def usage(script, flags):
    """The usage text of `script`, its one-test form taking `flags` before the phase."""
    return (f"usage: {script} {flags} <phase> <issue-spec-file> <test-path> [<target-test-id>]"
            f"\n       {script} [--step '<STEP>'] --branch-base <sha>"
            f" pin <issue-spec-file> <test-id>..."
            f"\n       {script} --branch-base <sha> test-change <issue-spec-file> <file>::<case>..."
            f"\n       {script} --fast-cmd '<CMD>' --branch-base <sha> branch <issue-spec-file>")
