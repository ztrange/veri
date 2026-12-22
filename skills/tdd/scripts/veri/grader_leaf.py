"""The grader leaf of grade-prose.sh: its prompt, its environment and the reading of its reply."""
import os
import re
import subprocess
import sys
import typing

import run_pins

GRADE_KEY = r"^(?!VERDICT|REASON:)\S+: "
BAD_GRADE = re.compile(GRADE_KEY + r"(?!PASS\b|FAIL\b)\S", re.M)


GRADER_INSTRUCTIONS = """You grade a piece of prose against a list of requirements. You judge only what the prose \
states or instructs, read as its reader (an AI agent following it) would read it. You do not judge whether the \
instructions are wise, and you do not judge behaviour.

Rules:
- `{{NAME}}` and `{{INCLUDE:...}}` are template slots filled in later. Never fail a requirement because of a slot; \
judge the literal text around it.
- A requirement PASSES when the prose clearly states or instructs it, in any wording. It FAILS when the prose omits \
it, contradicts it, or states something that would lead the reader to act against it.
- A requirement row that names a concrete artefact (a file, a section heading or an identifier) FAILS when the prose \
does not name that artefact too; substance alone does not discharge a named reference. A row that names no artefact \
passes on meaning alone, in any wording, so a unit wording such a row differently keeps PASS; the artefact rule is \
not substring matching.
- Judge each requirement independently.
- Answer from the text given here. Do not call any tool.
- An empty unit is graded FAIL on every requirement row without using any reading tool.

First, analyse each requirement against the prose in free text — quote the prose you rely on. Change your mind here \
if you need to.

Then end your reply with this block and nothing after it. Inside the block, one line per requirement, in the order \
given, starting with the requirement's ID exactly as written in the list (e.g. `DR4`), and no corrections:
BEGIN GRADES
<ID>: PASS — <reason, at most 20 words>
<ID>: FAIL — <reason, at most 20 words, quoting the failing prose when it exists>
VERDICT: PASS or VERDICT: REJECT
END GRADES
VERDICT is PASS only if every line inside the block is PASS."""


def prompt(unit, text, claims):
    rows = "".join("%s: %s\n" % tuple(row.split("\t", 1)) for row in claims.splitlines())
    return "%s\n\nUnit: %s\n\n%s\n\nRequirements:\n%s" % (GRADER_INSTRUCTIONS, unit, text, rows)


def modern_python_dir():
    check = "import sys; sys.exit(sys.version_info < (3, 12))"
    for folder in os.environ.get("PATH", "").split(os.pathsep):
        binary = os.path.join(folder, "python3")
        if os.access(binary, os.X_OK) and subprocess.run([binary, "-c", check]).returncode == 0:
            return folder + os.pathsep
    return ""


def grader_env(model):
    """The environment a grader leaf is launched with: a 3.12+ python3 first on PATH, VERI_MODEL set to model (so
    VERI_MODEL_GRADER cannot override it), no tools and no project CLAUDE.md."""
    env = dict(os.environ)
    env["PATH"] = modern_python_dir() + env.get("PATH", "")
    env.pop("VERI_MODEL_GRADER", None)
    env["VERI_MODEL"] = model
    env[run_pins.LEAF_TOOLS_SETTING] = ""
    env["VERI_LEAF_SKIP_PROJECT_CLAUDE_MD"] = "1"
    return env


class Grading(typing.NamedTuple):
    """One grading's answer. `code` is grade-prose.sh's exit (0 PASS, 1 REJECT, 2 no answer); `verdict` the grader's
    last word; `failing` the ids of the rows it failed; `lines` what grade-prose.sh prints, the failing rows' grade
    lines or the same-text refusal; `cost` the grader leaves' dollars; `grading_id` the `grading` event's id."""
    code: int
    verdict: str = None
    failing: tuple = ()
    lines: tuple = ()
    cost: float = None
    grading_id: str = None

    @property
    def out(self):
        """The bytes grade-prose.sh writes to stdout for this grading: nothing when no answer was obtained."""
        return "" if self.code == 2 else "\n".join(self.lines) + "\n"


def graded_ids(text):
    return re.findall(r"^(?!VERDICT)(\S+): (?:PASS|FAIL)\b", text, re.M)


def drop_off_list(lines, allowed):
    kept, dropped = [], []
    for line in lines:
        m = re.match(r"(?!VERDICT)(\S+): (?:PASS|FAIL)\b", line)
        if m and m.group(1) not in allowed:
            dropped.append(m.group(1))
        else:
            kept.append(line)
    if dropped:
        print("grade-prose.sh: ignoring graded IDs outside the prompt's list: %s"
              % ", ".join(sorted(set(dropped))), file=sys.stderr)
    return kept


def no_verdict(detail):
    print("grade-prose.sh: no verdict obtained: %s" % detail, file=sys.stderr)
    return Grading(2)


def keeps_protocol(reply, wanted):
    block = reply[reply.rindex("BEGIN GRADES"):]
    ids = graded_ids(block)
    return (len(set(ids)) == len(ids)
            and not BAD_GRADE.search(block) and not reply.partition("END GRADES")[2].strip())


def read_block(reply, wanted):
    """`(fault, failed grade lines, verdict words)` of a GRADES reply that must grade exactly the `wanted` ids;
    `fault` is why the reply is no verdict, and the other two are then None; else `fault` is None."""
    block, _, after = reply.partition("END GRADES")
    trailing = "\n".join(line for line in after.splitlines() if line.strip())
    if trailing:
        return "text after END GRADES: %s" % trailing, None, None
    for word in re.findall(GRADE_KEY + r"(\S+)", block, re.M):
        if word not in ("PASS", "FAIL"):
            return "grade word %s is neither PASS nor FAIL" % word, None, None
    got = graded_ids(block)
    if sorted(got) != sorted(wanted):
        missing = [i for i in wanted if i not in got]
        if missing:
            return "GRADES block is missing requirement IDs %s" % ", ".join(missing), None, None
        repeated = sorted({i for i in got if got.count(i) > 1})
        if repeated:
            return "GRADES block names requirement IDs repeated: %s" % ", ".join(repeated), None, None
        return ("GRADES block IDs %s do not match requirement IDs %s" % (", ".join(got), ", ".join(wanted)),
                None, None)
    failed = re.findall(r"^(?!VERDICT)\S+: FAIL\b.*$", reply, re.M)
    said = re.findall(r"^VERDICT: (\S+)", reply, re.M)
    if not said:
        return "the GRADES block has no VERDICT line", None, None
    if said[-1] != ("REJECT" if failed else "PASS"):
        return "VERDICT %s disagrees with the GRADES lines" % said[-1], None, None
    return None, failed, said
