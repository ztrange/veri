"""What codebase-health.sh measures of a Go repository by its fast run."""
import collections
import glob
import os
import re
import subprocess
import tempfile

from health_figures import FUNCTIONS_TESTED, GO_MOD, UNIT_SECONDS, UNIT_TESTS, failed_run, reading

GoSources = collections.namedtuple("GoSources", "unit_tests code_files")


def keep_each_profile(scratch, profile):
    KEEP_PROFILE = """#!/bin/sh
"$@"
status=$?
for arg; do
    case $arg in -test.coverprofile=*) cp "${{arg#*=}}" "$(mktemp {}.XXXXXX)" ;; esac
done
exit $status
"""
    wrapper = os.path.join(scratch, "exec")
    with open(wrapper, "w") as script:
        script.write(KEEP_PROFILE.format(profile))
    os.chmod(wrapper, 0o700)
    return wrapper


def merge_kept_profiles(profile):
    lines = {}
    for kept in glob.glob(f"{profile}.*"):
        with open(kept) as run_profile:
            lines.update(dict.fromkeys(run_profile))
    if lines:
        with open(profile, "w") as merged:
            merged.writelines(lines)


def go_entered(profile, reasons, names):
    with reading("go tool cover", reasons, FUNCTIONS_TESTED):
        try:
            report = subprocess.run(["go", "tool", "cover", f"-func={profile}"], capture_output=True, text=True)
        except FileNotFoundError:
            reasons[FUNCTIONS_TESTED] = "no go executable"
            return {}
        if report.returncode:
            reasons[FUNCTIONS_TESTED] = f"go tool cover exited {report.returncode}"
            return {}
        with open(GO_MOD) as go_mod:
            module = re.search(r"^module\s+(\S+)", go_mod.read(), re.MULTILINE)[1]
        entered_in = collections.Counter(line.split(":")[0] for line in report.stdout.splitlines()
                                         if not line.endswith("\t0.0%"))
        return {FUNCTIONS_TESTED: sum(entered_in[f"{module}/{name}"] for name in names)}
    return {}


def go_fast_run_figures(command, reasons, sources, timed_run):
    with tempfile.TemporaryDirectory() as scratch:
        profile = os.path.join(scratch, "profile")
        flags = (f"{os.environ.get('GOFLAGS', '')} -coverpkg=./... -coverprofile={profile} -count=1"
                 f" -exec={keep_each_profile(scratch, profile)}")
        run, seconds = timed_run(command, {"GOFLAGS": flags})
        if run.returncode:
            return failed_run(run.returncode, reasons)
        merge_kept_profiles(profile)
        tested = go_entered(profile, reasons, sources.code_files)
        return {UNIT_SECONDS: seconds, UNIT_TESTS: sources.unit_tests, **tested}
