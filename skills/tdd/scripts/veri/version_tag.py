"""The vN.M tag name: its pattern, its sort key and the name after the highest."""
import re

VERSION = re.compile(r"v([0-9]+)\.([0-9]+)")


def next_tag(tags):
    """The vN.M after the first of <tags> (`git tag --sort=-v:refname`'s lines) that is one; None when none is."""
    for tag in tags:
        version = VERSION.fullmatch(tag)
        if version:
            return "v%s.%d" % (version[1], int(version[2]) + 1)
    return None


def version_key(tag):
    found = VERSION.fullmatch(tag)
    return (int(found[1]), int(found[2])) if found else (-1, -1)
