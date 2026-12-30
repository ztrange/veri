"""The signs that tell whether a running leaf is stuck."""
import tunables


def poll_interval():
    return tunables.read("VERI_POLL", unless_empty="1")
