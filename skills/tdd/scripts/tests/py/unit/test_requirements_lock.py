"""requirements-dev.txt is a hash-checked lock of requirements-dev.in's direct pins and everything they pull in (#3967)."""
import importlib.metadata
import re

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

from conftest import ROOT

# The environment a lock serves: veri's Python floor, on Linux (CI) or macOS (the operator's machine).
FLOOR = [{"python_version": "3.12", "sys_platform": platform, "extra": ""} for platform in ("linux", "darwin")]


def requirements(path):
    """The logical lines of the requirements file <path>: continuations joined, comments and blanks dropped."""
    joined = re.sub(r"\\\n", " ", path.read_text())
    lines = (re.sub(r"(^|\s)#.*", "", line).strip() for line in joined.splitlines())
    return [line for line in lines if line]


def pulled_in(names):
    """The canonical names of <names> and of every package their installed metadata requires on the floor."""
    seen, todo = set(), [canonicalize_name(n) for n in names]
    while todo:
        name = todo.pop()
        if name in seen:
            continue
        seen.add(name)
        for raw in importlib.metadata.requires(name) or []:
            req = Requirement(raw)
            if req.marker is None or any(req.marker.evaluate(env) for env in FLOOR):
                todo.append(canonicalize_name(req.name))
    return seen


def test_requirements_dev_txt_locks_every_package_the_direct_pins_pull_in_each_with_a_sha256_hash_issue_3967():
    direct = [Requirement(line) for line in requirements(ROOT / "requirements-dev.in")]
    lock = requirements(ROOT / "requirements-dev.txt")
    pins = {canonicalize_name(line.split("==")[0]): line.split("==")[1].split()[0] for line in lock}
    unhashed = [line for line in lock if not re.search(r"==\S+ .*--hash=sha256:[0-9a-f]{64}\b", line)]
    header = ROOT.joinpath("requirements-dev.txt").read_text().split("\n\n")[0]
    entries = re.split(r"(?m)^(?=[\w.-]+==)", ROOT.joinpath("requirements-dev.txt").read_text())[1:]
    marked = {canonicalize_name(e.split("==")[0]) for e in entries
              if re.search(r"#\s+(?:via )?-r requirements-dev\.in\b", e)}
    names = {canonicalize_name(r.name) for r in direct}

    assert (sorted(marked - names), sorted(names - marked)) == ([], [])
    assert (len(direct) >= 1, unhashed, sorted(pulled_in(r.name for r in direct) - pins.keys())) == (True, [], [])
    assert {canonicalize_name(r.name): str(r.specifier) for r in direct} == {
        name: "==" + pins[name] for name in (canonicalize_name(r.name) for r in direct)}
    assert [word in header for word in ("requirements-dev.in", "pip download", "shasum -a 256", "pip-compile")] == [
        True, True, True, False], header


def test_ci_keys_its_pip_cache_on_the_lock_issue_3967():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text()

    assert re.findall(r"cache-dependency-path:\s*(\S+)", ci) == ["requirements-dev.txt"]


def test_coverage_7_18_1_is_a_direct_pin_locked_with_one_sha256_hash_per_platform_issue_6605():
    lock_text = (ROOT / "requirements-dev.txt").read_text()
    header = lock_text.split("\n\n")[0]
    platforms = set(re.findall(r"\b(?:macosx|manylinux)_\w+", header))
    pythons = set(re.findall(r"\b3\.\d+\b", header))
    locked = [line for line in requirements(ROOT / "requirements-dev.txt") if line.startswith("coverage==")]
    hashes = set(re.findall(r"--hash=sha256:([0-9a-f]{64})\b", " ".join(locked)))

    assert "coverage==7.18.1" in requirements(ROOT / "requirements-dev.in")
    assert [line.split()[0] for line in locked] == ["coverage==7.18.1"]
    assert (len(platforms), len(hashes)) == (4, len(pythons) * len(platforms))


def test_coverage_is_locked_with_the_wheels_pypi_publishes_for_python_3_12_and_3_13_issue_6605():
    published = {
        "cp312 macosx_11_0_arm64": "a8cc52786337ed6765ab152cd8e957fb92912799bd49910c23ac1c5a0ff6a901",
        "cp312 macosx_10_13_x86_64": "89eaed6c5d2a9ed52d4c93367e6b2c4aef9f238f47318f7baad584e568a3b0e8",
        "cp312 manylinux_2_5_x86_64": "a7932ac79214a137152d1512cf39c428d84be0c9310bbef7a1f9e52a4a05d049",
        "cp312 manylinux_2_17_aarch64": "2360cbb220e34c9fb07345e4b16c0dc56d154ae0948c90e2cbaf80ef8c58c093",
        "cp313 macosx_11_0_arm64": "2038fb278de50e50c8bd3521a93d8a58c5b5c49fec70df9ad676ff5bf6abd054",
        "cp313 macosx_10_13_x86_64": "f35c1d276ea0eef32b00bd4852a339d34ad278638aa462082bf62dc16f14c077",
        "cp313 manylinux_2_5_x86_64": "bc797797d9b49b89fe0bfa9dc6bf4b4cfdcb4744c65745d8dfdd3a22c139c367",
        "cp313 manylinux_2_17_aarch64": "61ebcdbeebee9deabdab1e9ac42f53d2741ce6cbd69219d7c272d73c9622df46",
    }
    header = " ".join((ROOT / "requirements-dev.txt").read_text().split("\n\n")[0].replace("\n#", " ").split())
    locked = " ".join(line for line in requirements(ROOT / "requirements-dev.txt") if line.startswith("coverage=="))
    hashes = set(re.findall(r"--hash=sha256:([0-9a-f]{64})\b", locked))

    assert [wheel for wheel, digest in published.items() if digest not in hashes] == []
    assert hashes - set(published.values()) == set()
    assert (sorted(set(re.findall(r"\b3\.\d+\b", header))), "once per `--python-version`" in header) == (
        ["3.12", "3.13"], True), header
