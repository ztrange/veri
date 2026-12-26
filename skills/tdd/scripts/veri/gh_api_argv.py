"""What a `gh api` command line asks for: its method and its endpoint."""
import re


def method(argv):
    body_option = re.compile(r"-[fF].*|--(?:field|raw-field|input)(?:=.*)?")
    for before, word in zip(argv, argv[1:], strict=False):
        if before in ("-X", "--method"):
            return word
        glued = re.fullmatch(r"(?:-X|--method=)(.+)", word)
        if glued:
            return glued[1]
    return "POST" if any(body_option.fullmatch(word) for word in argv) else "GET"


def endpoint(argv):
    value_options = ("-X", "--method", "-H", "-q", "--jq", "-f", "-F", "--field", "--input", "--raw-field",
                     "--header", "--hostname", "--cache", "-t", "--template", "-p", "--preview")
    return next(word for before, word in zip(argv[1:], argv[2:], strict=False)
                if not word.startswith("-") and before not in value_options)
