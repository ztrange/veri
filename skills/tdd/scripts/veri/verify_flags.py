"""The command-line flags run-verdict.sh and verify.sh share: which take a value."""

VALUE_FLAGS = ("--step", "--fast-cmd", "--supersede-base", "--branch-base", "--step-green", "--frozen-edit",
               "--missing-test")


def takes_a_value(word):
    return word in VALUE_FLAGS
