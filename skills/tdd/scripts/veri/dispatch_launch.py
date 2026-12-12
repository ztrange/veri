"""dispatch.sh's launch validation: the target its arguments ask for and the tunables it refuses at launch."""
import tunables
from dispatch_reads import parse_args


def _validated_target(argv, world, usage):
    """The target <argv> asks for, 0 with no argument; None, the complaint made, when the role state file, an argument
    or a tunable is bad."""
    if not argv:
        path = world.unreadable_role_state()
        if path is not None:
            world.complain(f"dispatch.sh: cannot read {path}\n")
            return None
    target = parse_args(argv) if argv else 0
    if target is None:
        world.complain(usage + "\n")
        return None
    return target if _tunables_accepted(world) else None


def _tunables_accepted(world):
    """Whether each tunable dispatch refuses at launch holds a good value; the first bad one is complained of."""
    whole_seconds = "a whole number of seconds"
    for name, unless_empty, ascii_only, must_be in (
            ("VERI_DISPATCH_RETRY_SLEEP", False, False, whole_seconds),
            ("VERI_QUEUE_POLLS", True, False, "a whole number of at least 2"),
            ("VERI_DISPATCH_TRANSIENT_BOUND", False, False, whole_seconds),
            ("VERI_RELEASE_PARKS_INTERVAL", True, True, whole_seconds),
            ("VERI_CONDUCTOR_TEST_WORKERS", False, False, "a whole number of at least 1")):
        value = tunables.get(name, unless_empty=unless_empty)
        if not ((value.isascii() or not ascii_only) and tunables.parses(name, value)):
            world.complain(f"dispatch.sh: {name} must be {must_be}\n")
            return False
    return True


validated_target = _validated_target
