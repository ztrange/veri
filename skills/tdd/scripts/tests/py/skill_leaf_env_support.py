"""The probe, the stage of linked scripts and the recorders the cases split from test_skill_leaf_env.py share."""
import hashlib
import pathlib
import re

from conftest import ROOT, SCRIPTS
from skill_sections import skill_red_and_green

SKILL = ROOT / "skills" / "tdd" / "SKILL.md"


SKILL_MD = "skills/tdd/SKILL.md"


SENTINEL = "make sentinel-test-cmd"


SENTINEL_ISSUE = "143"


LITERAL_STEP = "A title naming `kill " + chr(37) + "1`, the \"blind\" verifier, $HOME and the shell s own job spec"


STUB = """#!/bin/sh
printf '%s\\n' "${VERI_TEST_CMD-<unset>}" > "$VERI_TEST_SEEN"
printf '%s\\n' "${VERI_STEP-<unset>}" > "$VERI_TEST_SEEN.step"
printf '%s\\n' '{"type":"result","subtype":"success","is_error":false,"result":"ok"}'
"""


PLACEHOLDERS = (
    ("<test-cmd>", SENTINEL), ("<phase>", "red"), ("<k>", "1"), ("<n>", SENTINEL_ISSUE),
    ("<test-path>", "probe.test.sh"), ("<target-test-id>", "probe.test.sh::probe-target"), ("<green-sha>", "0123abc"),
    ("<fast-cmd>", "make probe-fast"), ("<onto-sha>", "0123abc"), ("<pre-rebase-sha>", "4567def"),
    ("<base-sha>", "89abcde"), ("<conflicting-files>", "probe.txt"), ("[target]", "probe-target"),
    ("<base>", "$(git log -1 --format=%H)"),  # the scratch tree's one commit: a recorded base (#4375)
    ("<branch-base>", "$(git log -1 --format=%H)"),  # 2c's spelling of the same recorded base (#4375)
    ('"$step_green"', "0123abc"),  # Refactor 1's shell variable, the step's own green tick (#4544)
    ("<id>…", "probe.test.sh"),  # the pin launch's test ids: a tracked id, as verify-pin refuses an untracked one (#4770)
)


class Shared:
    def __init__(self, root):
        self.root = root
        self.stages = {}


class Probe:
    def __init__(self, root, shared=None):
        self.root = root
        self.shared = shared or Shared(root / "shared")
        self.stub = root / "stub"
        self.run = root / "run"
        self.stub.mkdir()
        self.run.mkdir()
        (self.stub / "claude").write_text(STUB)
        (self.stub / "claude").chmod(0o755)
        self.problems = []
        self.launches = []

    def problem(self, lineno, line, text):
        self.problems.append(f"{SKILL_MD}:{lineno} {text}:{line}")


def runnable(launch, step=LITERAL_STEP):
    for placeholder, value in PLACEHOLDERS[:4]:
        launch = launch.replace(placeholder, value)
    launch = launch.replace("<STEP>", step)
    for placeholder, value in PLACEHOLDERS[4:]:
        launch = launch.replace(placeholder, value)
    opened = launch.find("<")
    if opened != -1 and ">" in launch[opened:]:
        return None
    return launch


EXPANDING_STEP = 'A title naming `kill ' + chr(37) + '1`, the "blind" verifier and $HOME reaches the leaf as written'


DETACH_RECORDER = """#!/bin/sh
printf '%s\\n' "${VERI_STEP-<unset>}" > "$VERI_TEST_SEEN"
step='<no --step argument>'
while [ "$#" -gt 0 ]; do
  if [ "$1" = --step ]; then step="${2-<--step with no value>}"; break; fi
  shift
done
printf '%s\\n' "$step" > "$VERI_TEST_SEEN.argv"
"""


TITLE_RECORDER = """#!/bin/sh
out="$VERI_TEST_SEEN.$(basename "$0" .sh)"
printf '%s\\n' "${VERI_STEP-<unset>}" > "$out"
for a in "$@"; do printf '%s\\n' "$a" >> "$out"; done
"""


LEDGER_STEPS_RECORDER = """#!/bin/sh
case "$1" in current|current-or-last-done) ;; *) exit 2 ;; esac
cat "$VERI_TEST_SEEN.current"
"""


def write_executable(path, text):
    path.write_text(text)
    path.chmod(0o755)


def recorder(probe, name, text):
    directory = probe.shared.root / "recorders"
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / name
    if not path.exists():
        write_executable(path, text)
    return path


def write_ledger(tree, steps):
    (tree / ".tdd" / f"issue-{SENTINEL_ISSUE}.md").write_text(f"# Plan for #{SENTINEL_ISSUE}\n\n{steps}")


def shared_stage(probe, titled):
    shared = probe.shared
    if titled not in shared.stages:
        stage = shared.root / f"stage-{len(shared.stages)}-scripts"
        stage.mkdir(parents=True)
        for script in sorted(SCRIPTS.glob("*.sh")) + [SCRIPTS / "lib", SCRIPTS / "prompts", SCRIPTS / "veri"]:
            if script.name != "detach-leaf.sh" and script.stem not in titled:
                (stage / script.name).symlink_to(script)
        (stage / "detach-leaf.sh").symlink_to(recorder(probe, "detach-leaf.sh", DETACH_RECORDER))
        for script in titled:
            if script == "ledger-steps":
                (stage / "ledger-steps.sh").symlink_to(recorder(probe, "ledger-steps.sh", LEDGER_STEPS_RECORDER))
            else:
                (stage / f"{script}.sh").symlink_to(recorder(probe, "title.sh", TITLE_RECORDER))
        shared.stages[titled] = stage
    return shared.stages[titled]


def stage_recorder(probe, tag, *titled):
    seen = probe.root / f"{tag}-seen"
    tree = probe.root / f"{tag}-tree"
    (tree / ".tdd").mkdir(parents=True)
    return shared_stage(probe, tuple(sorted(titled))), seen, tree


def read_answer(path, default):
    try:
        return path.read_text().rstrip("\n")
    except OSError:
        return default


def flat(err):
    return err.replace("\n", "")


def skill_and_refactor_text():
    return skill_red_and_green(SKILL) + "\n" + SKILL.with_name("REFACTOR-LOOP.md").read_text()


def numbered_lines(pattern, text=None):
    text = skill_and_refactor_text() if text is None else text
    return [(n, line) for n, line in enumerate(text.split("\n"), 1) if re.search(pattern, line)]


def recorded_arguments(seen, script):
    try:
        text = pathlib.Path(f"{seen}.{script}").read_text()
    except OSError:
        return None
    return text.removesuffix("\n").split("\n") if text else []


def scripts_fingerprint():
    found = {}
    paths = list(SCRIPTS.glob("*.sh")) + [p for sub in ("lib", "prompts") for p in (SCRIPTS / sub).rglob("*")]
    for path in sorted(paths):
        if path.is_file() and not path.is_symlink():
            found[str(path.relative_to(SCRIPTS))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return found
