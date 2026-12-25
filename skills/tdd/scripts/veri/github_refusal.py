"""The failed GitHub call github raises, and what kind of refusal gh's words describe."""


class NoAnswer(Exception):
    """<answer>: what was read before the failure; <detail>: gh's stderr for it, when captured."""
    def __init__(self, answer, detail=""):
        self.answer = answer
        self.detail = detail

    @property
    def kind(self):
        """refusal_kind of the detail, else of the answer when that is what carries gh's words."""
        return refusal_kind(self.detail or str(self.answer))


RATE_LIMIT = "rate-limit"
_RATE_LIMIT_MARKERS = ("rate limit",)
_RATE_LIMIT_HEADERS = ("retry-after", "x-ratelimit-remaining: 0")
_TRANSIENT_MARKERS = (
    "HTTP 5",
    "error connecting to api.github.com",
    "connection reset by peer",
    "i/o timeout",
    "TLS handshake timeout",
    "unexpected EOF",
    '": EOF',
)


def refusal_kind(text):
    """What kind of refusal gh's stderr <text> describes: "rate-limit" (the words `rate limit`, or a
    Retry-After or exhausted X-RateLimit-Remaining header), "transient" (an HTTP 5xx, no connection
    to api.github.com, or a connection reset, timed out, cut off mid-read or dropped with a bare EOF),
    else "refused". A rate limit outranks a transient marker in the same text."""
    lowered = text.lower()
    if any(m in text for m in _RATE_LIMIT_MARKERS) or any(m in lowered for m in _RATE_LIMIT_HEADERS):
        return RATE_LIMIT
    if any(m in text for m in _TRANSIENT_MARKERS):
        return "transient"
    return "refused"
