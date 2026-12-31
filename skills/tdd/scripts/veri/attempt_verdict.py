"""The verdict on one author attempt of a skill-edit step."""
import collections

Attempt = collections.namedtuple("Attempt", "before given put_back regrade")


def judged(job, attempt):
    return attempt.regrade()
