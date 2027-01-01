"""codebase_health's fast run of a Go repository."""
import collections
import glob
import os
import re
import subprocess
import tempfile

import go_measurement
import health_figures

GO_EXEC_KEEPING_PROFILES = """#!/bin/sh
"$@" || exit
for arg; do
    case $arg in -test.coverprofile=*) cp "${arg#*=}" "$(mktemp "${0%/*}/profile.XXXXXX")" ;; esac
done
"""


def go_entered(profiles, reasons, names):
    with health_figures.reading("go tool cover", reasons, health_figures.FUNCTIONS_TESTED):
        entered = set()
        for profile in profiles:
            try:
                report = subprocess.run(["go", "tool", "cover", f"-func={profile}"], capture_output=True, text=True)
            except FileNotFoundError:
                reasons[health_figures.FUNCTIONS_TESTED] = "no go executable"
                return {}
            if report.returncode:
                reasons[health_figures.FUNCTIONS_TESTED] = f"go tool cover exited {report.returncode}"
                return {}
            entered.update(line.split("\t")[0] for line in report.stdout.splitlines()
                           if not line.endswith("\t0.0%"))
        with open(go_measurement.GO_MOD) as go_mod:
            module = re.search(r"^module\s+(\S+)", go_mod.read(), re.MULTILINE)[1]
        entered_in = collections.Counter(function.split(":")[0] for function in entered)
        return {health_figures.FUNCTIONS_TESTED: sum(entered_in[f"{module}/{name}"] for name in names)}
    return {}


def go_fast_run_figures(command, reasons, timed_run, unit_tests, names):
    with tempfile.TemporaryDirectory() as scratch:
        profile = os.path.join(scratch, "profile")
        keeper = os.path.join(scratch, "exec")
        with open(keeper, "w") as script:
            script.write(GO_EXEC_KEEPING_PROFILES)
        os.chmod(keeper, 0o700)
        flags = f"{os.environ.get('GOFLAGS', '')} -coverpkg=./... -coverprofile={profile} -count=1 -exec={keeper}"
        run, seconds = timed_run(command, {"GOFLAGS": flags})
        if run.returncode:
            return health_figures.failed_run(run.returncode, reasons)
        tested = go_entered([profile, *glob.glob(f"{profile}.*")], reasons, names)
        return {health_figures.UNIT_SECONDS: seconds, health_figures.UNIT_TESTS: unit_tests, **tested}
