"""codebase_health's measurement of a Go repository."""
import collections
import glob
import os
import re
import subprocess
import tempfile

import health_figures

GO_MOD = "go.mod"
GO_SUFFIX = ".go"
GO_EXEC_KEEPING_PROFILES = """#!/bin/sh
"$@" || exit
for arg; do
    case $arg in -test.coverprofile=*) cp "${arg#*=}" "$(mktemp "${0%/*}/profile.XXXXXX")" ;; esac
done
"""
GO_UNDECLARING = re.compile(rb"""/\*.*?\*/|//[^\n]*|`[^`]*`|(["'])(?:\\.|[^\\])*?\1""", re.DOTALL)


def go_code(text):
    return GO_UNDECLARING.sub(b"", text)


def go_test_count(text):
    GO_TEST = re.compile(r"^func Test(?!Main\()(.)", re.MULTILINE)
    return sum(not first.islower() for first in GO_TEST.findall(go_code(text).decode()))


def go_function_count(name):
    GO_DECLARATION = re.compile(rb"^func ", re.MULTILINE)
    with open(name, "rb") as source:
        return len(GO_DECLARATION.findall(go_code(source.read())))


def no_go_dependencies(reason):
    for key in (health_figures.DEPENDENCIES, health_figures.DEPENDENCIES_DIRECT):
        health_figures.left_out(key, reason)
    return {}


def go_dependencies(reasons):
    GO_REQUIRE = re.compile(r"^require (?:\(((?://.*$|[^)/]|/(?!/))*)\)|(.*))", re.MULTILINE)
    GO_COMMENT_LINE = re.compile(r"^\s*//.*", re.MULTILINE)
    GO_MODULE = re.compile(r" v\S+(.*)")
    required = None
    with health_figures.reading(GO_MOD, reasons, health_figures.DEPENDENCIES, health_figures.DEPENDENCIES_DIRECT):
        with open(GO_MOD) as go_mod:
            required = GO_REQUIRE.findall(GO_COMMENT_LINE.sub("", go_mod.read()))
    if required is None:
        return {}
    module_tails = [tail for block, line in required for tail in GO_MODULE.findall(block or line)]
    if any(line.startswith("(") for _, line in required):
        return no_go_dependencies(f"a require block in {GO_MOD} is never closed")
    return {health_figures.DEPENDENCIES: len(module_tails),
            health_figures.DEPENDENCIES_DIRECT: sum("// indirect" not in tail for tail in module_tails)}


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
        with open(GO_MOD) as go_mod:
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


def go_build_bytes(reasons):
    main_packages = '{{if eq .Name "main"}}{{.ImportPath}}{{end}}'
    pattern = "./cmd/..." if os.path.isdir("cmd") else "./..."
    unread = health_figures.reading("the built programs", reasons, health_figures.BUILD_BYTES)
    with unread, tempfile.TemporaryDirectory() as scratch:
        try:
            listed = subprocess.run(["go", "list", "-f", main_packages, pattern],
                                    capture_output=True, check=True)
            programs = []
            for number, package in enumerate(listed.stdout.split()):
                programs.append(os.path.join(scratch, str(number)))
                subprocess.run(["go", "build", "-o", programs[-1], package], check=True)
        except subprocess.CalledProcessError as failed:
            health_figures.left_out(health_figures.BUILD_BYTES, f"go {failed.cmd[1]} exited {failed.returncode}")
            return {}
        except FileNotFoundError:
            health_figures.left_out(health_figures.BUILD_BYTES, "no go executable")
            return {}
        if not programs:
            health_figures.left_out(health_figures.BUILD_BYTES, "no main package")
            return {}
        return {health_figures.BUILD_BYTES: sum(os.path.getsize(program) for program in programs)}
    return {}
