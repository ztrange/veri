"""The awake clock's reading, and the command a test seam stands in for a clock."""
import errno
import subprocess
import time

import tunables


def clock_command(command):
    """A test seam's clock: <command> split on spaces, through /bin/sh when it is not executable; its stdout."""
    words = command.split()
    options = {"stdout": subprocess.PIPE, "stderr": subprocess.DEVNULL, "text": True}
    try:
        done = subprocess.run(words, **options)
    except OSError as error:
        if error.errno != errno.ENOEXEC:
            raise
        done = subprocess.run(["/bin/sh", *words], **options)
    return done.stdout.rstrip("\n")


def awake_seconds():
    command = tunables.read("VERI_AWAKE_CLOCK")
    if command:
        return int(clock_command(command))
    clock = getattr(time, "CLOCK_UPTIME_RAW", time.CLOCK_MONOTONIC)
    return int(time.clock_gettime(clock))
