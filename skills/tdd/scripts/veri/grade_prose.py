"""grade-prose.sh's entry point, run in-process."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import filecmp
import hashlib
import os
import re
import shutil
import sys
import tempfile
import time
import uuid

# graded_file and grader_leaf are imported inside the functions that use them, never here: a run pinned to a snapshot
# older than #5121 lacks both, and its signer() loads this file by path for the stamp formula.
import event
import leaf
import leaf_log
import markdown_sections
import requirements
import tunables
from extract_result import extract
from paths import SCRIPTS

USAGE = "usage: grade-prose.sh <requirements-file> <unit> | --signed <base>"
SAFEGUARD_MARKERS = ("safeguards stopped the response above", "stopped by a safety classifier",
                     "reasoning_extraction")
EFFORTS = ("low", "medium", "high", "xhigh", "max")


class HeadingCount(ValueError):
    """A heading unit's heading matches `count` unfenced heading lines of its file, not exactly one."""

    def __init__(self, count):
        super().__init__(count)
        self.count = count


def section(text, heading):
    """`heading`'s own text in `text`: its unfenced heading line up to the next unfenced heading line of any level.
    HeadingCount when the heading matches no unfenced heading line, or more than one."""
    found = [own for line, own in own_texts(text)[1:] if heading_text(line) == heading]
    if len(found) != 1:
        raise HeadingCount(len(found))
    return found[0]


def own_texts(text):
    """`text` cut at its unfenced heading lines, in file order: `(None, the text above the first heading)`, then
    `(heading line as written, its own text)` per heading line; the texts joined are `text`."""
    lines = re.findall(r"[^\n]*\n|[^\n]+\Z", text)
    flat = [" ".join(line.removesuffix("\n").splitlines()) for line in lines]
    fenced = markdown_sections.fenced_lines("\n".join(flat))
    fenced += [False] * (len(lines) - len(fenced))
    cuts = [[None, ""]]
    for line, plain, inside in zip(lines, flat, fenced, strict=True):
        if not inside and heading_text(plain) is not None:
            cuts.append([line.removesuffix("\n"), ""])
        cuts[-1][1] += line
    return [tuple(cut) for cut in cuts]


def claimed_headings(file, units=None):
    """The headings of every `<file>#<heading>` unit a tracked REQUIREMENTS.md lists; `units` are the listed units
    when the caller has read them already (None: read every list)."""
    if units is None:
        units = [unit for listed in requirements.lists() for unit in requirements.listed_units(listed)]
    return {unit.partition("#")[2] for unit in units if unit.partition("#")[0] == file and "#" in unit}


def signed_text(unit, text, units=None):
    """What `unit` signs and the grader is shown, from `text`, its unit text. A whole-file unit whose file has a listed
    heading unit is split: its view is the file's heading lines, a blank line, then the text above the first heading
    and the own text of every section no listed heading unit claims, in file order. Any other unit signs `text`."""
    file, _, heading = unit.partition("#")
    claimed = set() if heading else claimed_headings(file, units)
    if not claimed:
        return text
    cuts = own_texts(text)
    return ("".join(line + "\n" for line, _ in cuts if line is not None) + "\n"
            + "".join(own for line, own in cuts if line is None or heading_text(line) not in claimed))


def heading_text(line):
    """The heading a line of hashes names, None when the line is no heading line."""
    line = " ".join(line.splitlines())
    hashes = len(line) - len(line.lstrip("#"))
    return line[hashes:].strip() if hashes else None


def grader_conf():
    """grader.conf's `key=value` lines as {key: value}, comments skipped, a line with no `=` read as the model (as
    grader.conf files older than the `key=` form name it); ValueError on a repeated key, since which
    of two values the grader ran at would otherwise be a silent choice."""
    settings = {}
    with open(os.path.join(SCRIPTS, "..", "grader.conf"), encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                key, equals, value = line.partition("=")
                key = key.strip() if equals else "model"
                value = value if equals else line
                if key in settings:
                    raise ValueError("grader.conf repeats the key %s" % key)
                settings[key] = value.strip().strip("'\"")
    return settings


def grader_model():
    return grader_conf().get("model", "")


def read(file):
    with open(file, encoding="utf-8") as f:
        return f.read()


def unit_text(unit, reader=None):
    """`unit`'s text: a whole-file unit's file, a `file#heading` unit's own text (ValueError naming the unit and the
    count when its heading matches no unfenced heading line of its file, or more than one)."""
    file, _, heading = unit.partition("#")
    text = (reader or read)(file)
    if not heading:
        return text
    try:
        return section(text, heading)
    except HeadingCount as e:
        raise ValueError("%s: its heading matches %d unfenced heading lines of %s, not one"
                         % (unit, e.count, file)) from e


def signature(path, unit, text=None, units=None):
    """The stamp of `unit` under the list `path` names; `text` is the unit's text (None: the working tree's); `units`
    the listed units, when the caller has read them (None: claimed_headings reads every list)."""
    parts = [unit_text(unit) if text is None else text, requirements.claims(path, unit), grader_model()]
    parts[0] = signed_text(unit, parts[0], units)
    return stamp(with_effort(parts, grader_conf().get("effort")))


def with_effort(parts, effort):
    """What a signature stamps: the unit text, its rows and the grader model, and the effort level only when
    grader.conf sets one, so a grader.conf without an effort= line stamps the three parts it always did."""
    return parts + ([] if effort is None else [effort])


def stamp(parts):
    return hashlib.sha256("\0".join(parts).encode("utf-8")).hexdigest()


def signer():
    own = os.path.join("skills", "tdd", "scripts", "veri", "grade_prose.py")
    if not os.path.isfile(own) or filecmp.cmp(own, __file__, shallow=False):
        return sys.modules[__name__]
    import importlib.util
    tree = importlib.util.module_from_spec(spec := importlib.util.spec_from_file_location("tree_grade_prose", own))
    sys.path.append(siblings := os.path.abspath(os.path.dirname(own)))
    loaded = set(sys.modules)
    try:
        spec.loader.exec_module(tree)
    finally:
        sys.path.remove(siblings)
        for name in set(sys.modules) - loaded:  # a sibling only the tree has must not stay importable here
            if os.path.dirname(getattr(sys.modules[name], "__file__", None) or "") == siblings:
                del sys.modules[name]
    return tree


def signed(base):
    """`grade-prose.sh --signed <base>`: one `<requirements file>\t<unit>` line per unit signed_units lists between
    `<base>` and HEAD that is not current; exit 0, an empty list included, or 2 when git cannot read either tree."""
    import git
    import graded_file
    try:
        pairs = graded_file.signed_units(graded_file.graded_at(base), graded_file.graded_at("HEAD"))
    except git.GitFailed as e:
        print("grade-prose.sh: --signed %s: %s" % (base, e), file=sys.stderr)
        return 2
    stale = [(p, u) for p, u in pairs if not current(p, u)]
    sys.stdout.write("".join("%s\t%s\n" % pair for pair in stale))
    return 0


def current(path, unit):
    """Whether `unit`'s GRADED signature equals its signature under `path`; False when its file cannot be read."""
    import graded_file
    try:
        return graded_file.graded_signature(unit) == signature(path, unit)
    except OSError:
        return False


def listed_pairs(path):
    """Every (list, unit) pair the tracked lists name, `path` first, and the units alone."""
    listed = [(p, u) for p in requirements.lists(path) for u in requirements.listed_units(p)]
    return listed, [u for _, u in listed]


def owed_listed(path="REQUIREMENTS.md"):
    import graded_file
    listed, units = listed_pairs(path)
    owed = [(p, u) for p, u in listed if graded_file.graded_signature(u) != signature(p, u, units=units)]
    return owed, list(graded_file.orphans(units))


def convert(path):
    import graded_file
    with requirements.parsed_once():
        listed, units = listed_pairs(path)
        formula = signer()
        for p, unit in listed:
            try:
                tree = formula.signature(p, unit, units=units)
            except Exception as e:
                print("grade-prose.sh: signature-formula-disagreement: %s: the tree's formula gave none (%s)"
                      % (unit, e),
                      file=sys.stderr)
                return 2
            own = tree if formula is sys.modules[__name__] else signature(p, unit, units=units)
            if own != tree:
                graded_file.resign(unit, own, tree)


def main(argv):
    if argv == ["--owed"]:
        path = "REQUIREMENTS.md"
        return max([printed(grade_unit(p, unit)) for p, unit in owed_listed(path)[0]], default=0)
    if argv == ["--convert"]:
        return convert("REQUIREMENTS.md")
    if argv[:1] == ["--signed"] and len(argv) == 2:
        return signed(argv[1])
    if len(argv) != 2:
        print(USAGE, file=sys.stderr)
        return 2
    path, unit = argv
    return printed(grade_unit(path, unit))


def safeguard_stopped(raw):
    """Whether the grader's stream says a model safeguard stopped it; a relaunch is stopped again."""
    return any(marker in raw for marker in SAFEGUARD_MARKERS)


def stopped_short(raw):
    """Whether a safeguard stopped the grader before any GRADES block; a follow-up then stops, never relaunched."""
    return "BEGIN GRADES" not in extract(raw) and safeguard_stopped(raw)


def safeguard_stop():
    import grader_leaf
    print("grade-prose.sh: safeguard stop: a model safeguard stopped the grader's reply", file=sys.stderr)
    return grader_leaf.Grading(2)


def follow_up_fault(raw):
    """A follow-up launch's end of grading: no verdict when it exited non-zero (None), a safeguard stop when one
    stopped it short; None when its reply is to be read."""
    import grader_leaf
    if raw is None:
        return grader_leaf.no_verdict("the grader leaf exited non-zero")
    return safeguard_stop() if stopped_short(raw) else None


def printed(grading):
    sys.stdout.write(grading.out)
    return grading.code


def grading_inputs(path, unit, read=None):
    """`(None, (model, effort, text, shown, claims))`, or `(the refusing Grading, None)` with its reason on stderr."""
    import grader_leaf
    try:
        model = grader_model()
        effort = grader_conf().get("effort")
    except ValueError as e:
        print("grade-prose.sh: %s" % e, file=sys.stderr)
        return grader_leaf.Grading(2), None
    if not re.search(r"(^|-)\d+(-|$)", model):
        print("grade-prose.sh: grader.conf model %r names no version" % model, file=sys.stderr)
        return grader_leaf.Grading(2), None
    if effort is not None and effort not in EFFORTS:
        print("grade-prose.sh: grader.conf effort %r is not one of %s" % (effort, ", ".join(EFFORTS)), file=sys.stderr)
        return grader_leaf.Grading(2), None
    try:
        text = unit_text(unit, read)
    except ValueError as e:
        print("grade-prose.sh: %s" % e, file=sys.stderr)
        return grader_leaf.Grading(2), None
    shown = signed_text(unit, text)
    claims = requirements.claims(path, unit)
    if not claims.strip():
        return grader_leaf.no_verdict("%s has no requirements list for %s" % (path, unit)), None
    return None, (model, effort, text, shown, claims)


class GraderLaunches:
    """One grading's grader launches, each one's stream kept under .tdd under its own name."""

    def __init__(self, unit, shown, claims, model, effort):
        import grader_leaf
        self.unit, self.shown, self.claims = unit, shown, claims
        self.effort_args = () if effort is None else ("--effort", effort)
        self.env = grader_leaf.grader_env(model)
        self.counts = {}

    def launch(self, path, retry=""):
        """Run the grader leaf on the prompt file `path`: its stream, None when it exited non-zero."""
        self.counts[retry] = self.counts.get(retry, 0) + 1
        retry += "" if self.counts[retry] == 1 else ".%d" % self.counts[retry]
        ran = leaf.launch("grade-prose", path, *self.effort_args, env=self.env)
        live = os.path.join(".tdd", "grade-prose.log")
        try:
            with open(live, encoding="utf-8") as log:
                text = log.read()
        except FileNotFoundError:
            text = ""
        # A safeguard-stopped grader exits non-zero (#5387's did); its stream, not its exit, names the stop.
        if ran.returncode and not safeguard_stopped(text):
            return None
        shutil.copyfile(live, os.path.join(
            ".tdd", "grade-prose-" + re.sub(r"[^A-Za-z0-9._-]", "_", self.unit) + retry + ".log"))
        return text

    def launch_rows(self, ids):
        """`launch` on a prompt holding only the claims rows `ids` names."""
        import grader_leaf
        rows = "".join(r + "\n" for r in self.claims.splitlines() if r.split("\t", 1)[0] in ids)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as g:
            g.write(grader_leaf.prompt(self.unit, self.shown, rows))
        try:
            return self.launch(g.name, ".rows")
        finally:
            os.unlink(g.name)


def first_reply(launches, prompt, wanted, retries):
    """Launch the grader on the full-list prompt file `prompt`, relaunching a reply that breaks the protocol, and
    remove the file: `(None, stream, reply)`, or `(the ending Grading, None, None)` when the leaf exited non-zero."""
    import grader_leaf
    try:
        for _ in range(retries + 1):
            raw = launches.launch(prompt)
            if raw is None:
                return grader_leaf.no_verdict("the grader leaf exited non-zero"), None, None
            reply = extract(raw)
            if "BEGIN GRADES" in reply and grader_leaf.keeps_protocol(reply, wanted):
                break
            if "BEGIN GRADES" not in reply and safeguard_stopped(raw):
                break
    finally:
        os.unlink(prompt)
    return None, raw, reply


def with_missing_rows(launches, reply, wanted):
    """Ask once for the rows of `wanted` a well-formed `reply` left out and merge the answer into it:
    `(None, reply)`, or `(the ending Grading, None)` when the follow-up gives no verdict or leaves a row out."""
    import grader_leaf
    seen = grader_leaf.graded_ids(reply)
    missing = [i for i in wanted if i not in seen]
    if not (missing and "END GRADES" in reply and grader_leaf.keeps_protocol(reply, wanted)):
        return None, reply
    more = launches.launch_rows(set(missing))
    if (ended := follow_up_fault(more)) is not None:
        return ended, None
    follow = extract(more)
    if "BEGIN GRADES" in follow:
        follow = follow[follow.rindex("BEGIN GRADES"):].partition("END GRADES")[0]
        added = grader_leaf.drop_off_list(
            [line for line in follow.splitlines()[1:] if not line.startswith("VERDICT")], missing)
        kept = [line for line in reply.partition("END GRADES")[0].splitlines() if not line.startswith("VERDICT")]
        lines = kept + added
        verdict = "REJECT" if any(": FAIL" in line for line in lines) else "PASS"
        reply = "\n".join(lines + ["VERDICT: " + verdict, "END GRADES"])
    still = [i for i in missing if i not in grader_leaf.graded_ids(reply)]
    if still:
        return grader_leaf.no_verdict("GRADES block is missing requirement IDs %s; the follow-up for them was tried"
                                      % ", ".join(still)), None
    return None, reply


def confirmed_failures(launches, failed, retries):
    """Re-grade the `failed` lines' rows twice, keeping a line only when its row fails every time:
    `(None, lines)`, or `(the ending Grading, None)` when a re-grade gives no verdict on the rows asked about."""
    import grader_leaf
    asked = {line.split(":")[0] for line in failed}
    counted = set(asked)
    for _ in range(2):
        for _try in range(retries + 1):
            more = launches.launch_rows(asked)
            if (ended := follow_up_fault(more)) is not None:
                return ended, None
            again = extract(more)
            if "BEGIN GRADES" in again and grader_leaf.keeps_protocol(again, asked):
                break
        if not asked <= set(grader_leaf.graded_ids(again)):
            return grader_leaf.no_verdict("the re-grade has no GRADES block for the rows it was asked about"), None
        counted &= set(re.findall(r"^(?!VERDICT)(\S+): FAIL\b", again, re.M))
    return None, [line for line in failed if line.split(":")[0] in counted]


def agreed_signature(path, unit, read, text, ours):
    """The stamp the tree's own formula gives `unit`, `ours` when the tree's formula is the running one:
    `(None, stamp)`, or `(the ending Grading, None)` when the tree's formula gives none."""
    import grader_leaf
    try:
        own = signer()
        if own is sys.modules[__name__]:
            sig = ours
        else:
            sig = own.signature(path, unit) if read is None else own.signature(path, unit, text)
    except Exception as e:
        print("grade-prose.sh: signature-formula-disagreement: %s: the running grader signs %s, the tree's formula "
              "gave none (%s)"
              % (unit, ours, e), file=sys.stderr)
        return grader_leaf.Grading(2), None
    return None, sig


def confirmed_verdict(launches, raw, reply, wanted, retries):
    """What the first `reply` of the stream `raw` comes to, missing rows asked for and failed rows re-graded:
    `(None, failed rows, verdict lines)`, or `(the ending Grading, None, None)` when there is no verdict."""
    import grader_leaf
    if "BEGIN GRADES" not in reply:
        if safeguard_stopped(raw):
            return safeguard_stop(), None, None
        return grader_leaf.no_verdict("the reply has no BEGIN GRADES block"), None, None
    reply = "\n".join(grader_leaf.drop_off_list(reply[reply.rindex("BEGIN GRADES"):].split("\n"), wanted))
    ended, reply = with_missing_rows(launches, reply, wanted)
    if ended is not None:
        return ended, None, None
    fault, failed, said = grader_leaf.read_block(reply, wanted)
    if fault:
        return grader_leaf.no_verdict(fault), None, None
    if failed:
        ended, failed = confirmed_failures(launches, failed, retries)
        if ended is not None:
            return ended, None, None
        if not failed:
            said = ["PASS"]
    return None, failed, said


def settled(path, unit, read, inputs, verdict, failed, cost):
    """Journal the `grading` event of `verdict`, compare the signature with the tree's formula, then record the PASS
    or the REJECT: the grading's `Grading`."""
    import graded_file
    import grader_leaf
    model, effort, text, shown, claims = inputs
    grading_id = uuid.uuid4().hex
    event.append_at(event.RunPlace(".", {}), "grading", ["unit=" + unit, "verdict=" + verdict,
                                       "failing=" + ",".join(line.split(":")[0] for line in failed),
                                       "cost_usd=%s" % leaf_log.plain(cost), "id=" + grading_id,
                                       "effort=" + (effort or "default")])
    ours = stamp(with_effort([shown, claims, model], effort))
    ended, sig = agreed_signature(path, unit, read, text, ours)
    if ended is not None:
        return ended
    answered = dict(verdict=verdict, failing=tuple(line.split(":")[0] for line in failed), cost=cost,
                    grading_id=grading_id)
    rejected = os.path.join(".tdd", "grade-prose-rejected")
    if not failed:
        if os.path.exists(rejected):
            with open(rejected, encoding="utf-8") as f:
                earlier = [line for line in f.read().splitlines()
                           if line.split(" ")[:2] == [unit, sig]]
            if earlier:
                return grader_leaf.Grading(
                    1, lines=("grade-prose.sh: %s was REJECTed on this same text (%s); change the text "
                              "before it can be signed" % (unit, earlier[-1]),), **answered)
        graded_file.record_graded(unit, sig, grading_id)
    else:
        os.makedirs(".tdd", exist_ok=True)
        with open(rejected, "a", encoding="utf-8") as f:
            f.write("%s %s %s %s\n" % (unit, sig, time.strftime("%Y-%m-%d"), grading_id))
    return grader_leaf.Grading(1 if failed else 0, lines=tuple(failed), **answered)


def grade_unit(path, unit, read=None):
    """Grade `unit` against the requirements list `path` names: what `grade-prose.sh <path> <unit>` does.

    `read(file)` answers the text of the unit's file (None: `read`, the working tree). Launches the grader leaf
    (retrying a reply without a verdict, and re-grading failed rows), signs the unit into its GRADED file on PASS,
    appends a `grading` event, and returns a `Grading`: code 0 PASS; 1 REJECT; 2 no answer (a grader model naming
    no version, a grader.conf key repeated or effort level unknown, no requirements list, a reply that breaks the
    protocol, a signature disagreement), whose reason is
    on stderr."""
    import grader_leaf
    refused, inputs = grading_inputs(path, unit, read)
    if refused is not None:
        return refused
    model, effort, text, shown, claims = inputs
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as f:
        f.write(grader_leaf.prompt(unit, shown, claims))
    launches = GraderLaunches(unit, shown, claims, model, effort)
    raw_retries = tunables.get("VERI_NO_VERDICT_RETRIES", unless_empty=True)
    try:
        retries = tunables.tokens(raw_retries)
    except ValueError:
        print("grade-prose.sh: VERI_NO_VERDICT_RETRIES must be a non-negative integer, got '%s'"
              % raw_retries, file=sys.stderr)
        return grader_leaf.Grading(2)
    wanted = [row.split("\t", 1)[0] for row in claims.splitlines()]
    ended, raw, reply = first_reply(launches, f.name, wanted, retries)
    if ended is not None:
        return ended
    cost = leaf_log.cost(raw.splitlines())
    ended, failed, said = confirmed_verdict(launches, raw, reply, wanted, retries)
    if ended is not None:
        return ended
    return settled(path, unit, read, inputs, said[-1], failed, cost)


if __name__ == "__main__":
    import entry
    entry.run(main, sys.argv[1:])
