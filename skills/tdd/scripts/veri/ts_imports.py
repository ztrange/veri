"""TypeScript import resolution: the paths an import specifier can name, `tsconfig.json` `paths` aliases included."""
import json
import os
import re

JSON_STRING = rb'("(?:\\.|[^"\\])*")|'
COMMENT = rb"//[^\n]*|/\*(?s:.*?)\*/"
TRAILING_COMMA = rb",(?=\s*[}\]])"


def parsed_jsonc(text):
    for dropped in (COMMENT, TRAILING_COMMA):
        text = re.sub(JSON_STRING + dropped, lambda match: match[1] or b"", text)
    return json.loads(text)


def tsconfig_paths(directory):
    """The nearest tsconfig.json in or above <directory>: the directory its `paths` targets start from, and `paths`."""
    while directory and not os.path.isfile(os.path.join(directory, "tsconfig.json")):
        directory = os.path.dirname(directory)
    try:
        with open(os.path.join(directory, "tsconfig.json"), "rb") as handle:
            text = handle.read()
    except OSError:
        text = b""
    try:
        options = parsed_jsonc(text or b"{}").get("compilerOptions", {})
    except ValueError:
        options = {}
    return os.path.join(directory, options.get("baseUrl", ".")), options.get("paths", {})


def destinations(here, specifier):
    """The paths an import of <specifier> from directory <here> can name; none when it is neither relative nor an
    alias."""
    if re.match(r"\.\.?(/|$)", specifier):
        return [os.path.normpath(os.path.join(here, specifier))]
    base, paths = tsconfig_paths(here)
    matches = {}
    for pattern in paths:
        match = re.fullmatch(re.escape(pattern).replace(r"\*", "(.*)"), specifier)
        if match:
            matches[pattern] = "".join(match.groups())
    if not matches:
        return []
    best = max(matches, key=lambda pattern: ("*" not in pattern, len(pattern.split("*")[0])))
    return [os.path.normpath(os.path.join(base, t.replace("*", matches[best]))) for t in paths[best]]
