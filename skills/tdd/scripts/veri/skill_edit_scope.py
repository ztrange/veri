"""The scope check of a skill-edit step."""
import re

import skill_edit_files


def _blocks(text):
    blocks = []
    for line in text.splitlines(True):
        after_blank = blocks and blocks[-1].splitlines()[-1].strip() == ""
        if blocks and not line.startswith("#") and not re.match(r"(- |\* |\d+\. )", line) \
                and not (after_blank and line.strip() and not line[0].isspace()):
            blocks[-1] += line
        else:
            blocks.append(line)
    return blocks


def _outside_scope(job, old, new):
    """The first line of a block outside the scope that `new` changes or removes, else None."""
    blocks = _blocks(old)
    if not any(span in b for b in blocks for span in job.scope):
        return None
    outside = [b for i, b in enumerate(blocks) if i not in _scoped_indexes(blocks, job.scope)]
    kept = [_trimmed(b) for b in _blocks(new)]
    return next((b.splitlines()[0] for b in outside if _trimmed(b) not in kept), None)


def _level(block):
    match = re.match(r"(#+) ", block)
    return len(match.group(1)) if match else 0


def _scoped_indexes(blocks, scope):
    """Indexes of blocks in a section holding a scope span; the whole unit if no heading is above."""
    scoped = set()
    for i, block in enumerate(blocks):
        if not any(span in block for span in scope):
            continue
        scoped.add(i)
        above = next((j for j in range(i, -1, -1) if _level(blocks[j])), None)
        if above is None:
            scoped.update(range(len(blocks)))
            continue
        level = _level(blocks[above])
        end = next((k for k in range(i + 1, len(blocks)) if 0 < _level(blocks[k]) <= level), len(blocks))
        scoped.update(range(above, end))
    return scoped


def _trimmed(block):
    """`block` without its trailing blank lines."""
    lines = block.splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    return "\n".join(lines)


def _outside_heading(unit, file, old, new):
    """The first line of `file` outside the heading unit's own text that `new` changes, else None."""
    rest = []
    for text in (old, new):
        own = skill_edit_files.unit_text_in({file: text.encode("utf-8", "surrogateescape")}, unit)
        rest.append(text.replace(own, "", 1).splitlines())
    return next((a for a, b in zip(rest[0] + [""], rest[1] + [""], strict=False) if a != b), None)


def scope_verdict(job, file, before):
    """(1, the FAIL reason) when the attempt changed text outside the step's scope, else (0, "")."""
    snapshots = ({file: before.get(file, b"")}, skill_edit_files.read_existing([file]))
    old, new = (s.get(file, b"").decode("utf-8", "surrogateescape") for s in snapshots)
    stray = _outside_scope(job, *(skill_edit_files.unit_text_in(s, job.unit) for s in snapshots))
    if stray is None:
        stray = _outside_heading(job.unit, file, old, new)
    if stray is None:
        return 0, ""
    return 1, "FAIL: the edit changed text outside the step's scope: %s\n" % stray
