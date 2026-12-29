"""coupling.sh: the pairs of code files, one changed in a range, that import or invoke each other (PRD 032.8, #4556)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import functools
import os
import re
import sys
import warnings

import case_reader
import entry
import git
import stem_walk

USAGE = "usage: coupling.sh <branch-base>"


def code(path):
    """Whether <path> is a non-test file whose extension is not a prose one."""
    prose = frozenset((".md", ".txt", ".rst"))
    return not case_reader.is_test_path(path) and os.path.splitext(path)[1] not in prose


def importing(stem_, text):
    """Whether <text>, as stem_walk.texts reads it, holds an import statement of the module <stem_>."""
    word = re.escape(os.fsencode(stem_))
    return any(re.search(pattern, text, re.MULTILINE) for pattern in (
        rb"^[ \t]*import[ \t]+(?:[\w.]+(?:[ \t]+as[ \t]+\w+)?[ \t]*,[ \t]*)*(?:[\w.]+\.)?" + word + rb"(?![\w.])",
        rb"^[ \t]*from[ \t]+(?:[\w.]*\.)?" + word + rb"(?:\.[\w.]+)?[ \t]+import\b",
        rb"^[ \t]*from[ \t]+[\w.]+[ \t]+import[ \t]+(?:\([\s\w,]*?|[\w, \t]*?)(?<![\w.])" + word + rb"(?![\w.])",
    ))


def invoking(stem_, ext, text):
    """Whether <text> runs the script <stem_> by path, its name ending in `.sh`, `.py` or <ext>: a whole string
    literal that is a path holding a `/`, or the bare name as an argument (after `(`, `[` or `,`); an unquoted path
    after a `/` ending a word outside any quote on its line, as a shell command line has it; or, extensionless, after a
    `/` closing a quoted module path. A name inside a comment (`//`, `#` or `/* */`; only `#` when <ext> is `.py`,
    since pairs() reads <text> from a file of <ext>'s language) or a longer string
    (a message, `"x.sh: ..."`), or a bare name after `=` or an operator (a `who="x.sh"` label, a `"x.py" in command`
    test) runs nothing, nor does one a Python <text> only holds in a tuple or list (held_elements())."""
    # A string literal closed on its own line, kept whole so a comment marker inside it opens nothing, or a comment
    # opened at a line's start or after whitespace, never mid-word (a URL's `://`, a shell `${x//a/b}`, `${0%/*}` or
    # `lib/*`): a `#` line, or, outside Python, whose `//` is floor division and which has no `/* */`, a `//` line or a
    # `/* */` across lines.
    string = rb"(\"[^\"\n]*\"|'[^'\n]*'|`[^`\n]*`)"
    comments = {True: re.compile(string + rb"|(?<!\S)(?:#.*|//.*|/\*[\s\S]*?\*/)"),
                False: re.compile(string + rb"|(?<!\S)#.*")}
    if ext == ".py":
        text = stem_walk.underscored(without_held(text))
    word = re.escape(os.fsencode(stem_))
    name = word + rb"\.(?:" + b"|".join(re.escape(e) for e in {b"sh", b"py", os.fsencode(ext.lstrip("."))} if e) + rb")"
    literal = re.compile(rb"(['\"])[^'\"\n]*/" + name + rb"\1|[(\[,][ \t]*(['\"])" + name + rb"\2")
    unquoted = re.compile(rb"/" + name + rb"(?=[\s;|&)]|$)")
    uncommented = comments[ext != ".py"].sub(lambda m: m.group(1) or b"", text)
    if literal.search(uncommented) or re.search(rb"/" + word + rb"['\"]", uncommented):
        return True
    return any(not (line[:m.start()].count(b"'") % 2 or line[:m.start()].count(b'"') % 2)
               for line in uncommented.splitlines() for m in unquoted.finditer(line))


def rooted_or_web(other, m):
    target, bare, stem_ = (stem_walk.underscored(n) for n in
                           (os.fsdecode(m.group(2)), "/" + os.path.splitext(other)[0], stem_walk.stem(other)))
    climbing = target.startswith("/") and ".." in target.split("/")
    foreign = target.endswith("/" + stem_) and not climbing and not bare.endswith(target)
    return b"" if foreign else m.group(0)


def without_non_references(path, other, text):
    """<text> of the file <path> less each `import type ... from`, `export type ... from` and `import { type ... } from`
    (every name typed) statement, and each quoted relative path that does not resolve to <other> with the
    `import ... from` or `import ... = require(` clause before it; in JavaScript and TypeScript, also each quoted
    extensionless path to <other>'s stem from a web address's scheme, or from `/` without `..`, that <other>'s path does
    not end with."""
    js = ".js"

    def kept(m):
        target = os.path.normpath(os.path.join(os.path.dirname(path), os.fsdecode(m.group(2))))
        target, named, bare = (stem_walk.underscored(n) for n in (target, other, os.path.splitext(other)[0]))
        emitted = {".ts": (js,), ".tsx": (js, ".jsx"), ".mts": (".mjs",), ".cts": (".cjs",)}
        if target in [bare + e for e in emitted.get(os.path.splitext(other)[1], ())]:
            return m.group(0)[:-len(os.path.splitext(target)[1] + "'")] + m.group(1)
        return m.group(0) if target in (named, bare) else b""

    relative = re.compile(rb"(?:^[ \t]*import\b[^'\"]*?(?:\bfrom\s*|require\())?(['\"])(\.\.?/[^'\"\n]*)\1",
                          re.MULTILINE)
    comment = rb"//[^\n]*\n|/\*(?:[^*]|\*(?!/))*\*/"
    gap = rb"(?:\s|" + comment + rb")*"
    type_only = re.compile(rb"^[ \t]*(?:import\s+type\b\s*[\w{*](?:[^'\"/]|" + comment + rb")*?\bfrom"
                           rb"|export\s+type\s*[{*](?:[^'\"}/]|" + comment + rb")*\}?\s*from"
                           rb"|import\s*\{" + gap + rb"(?:type\s+(?:[^,{}'\"/]|" + comment + rb")+"
                           rb"(?:," + gap + rb"|(?=\})))+\}\s*from)"
                           rb"\s*(['\"])[^'\"\n]*\1", re.MULTILINE)
    text = relative.sub(kept, type_only.sub(b"", text))
    if os.path.splitext(other)[1] not in (js, ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts"):
        return text
    return re.sub(rb"(['\"])((?:/|(?:https?|wss?)://)[^'\"\n]*)\1", functools.partial(rooted_or_web, other), text)


def bound(target, value):
    """Each (name, tuple or list) pair that assigning <value> to <target> binds, unpacked where both are written out."""
    written = (ast.Tuple, ast.List)
    if isinstance(target, ast.Name) and isinstance(value, written):
        yield target.id, value
    elif isinstance(target, written) and isinstance(value, written) and len(target.elts) == len(value.elts):
        for pair in zip(target.elts, value.elts, strict=True):
            yield from bound(*pair)


def strings(group, indexed):
    """The constants of the tuple or list <group> but its paths, and those nested in it unless it is <indexed>: an
    element of it read out may then be a whole list."""
    for element in group.elts:
        if isinstance(element, ast.Constant) and "/" not in str(element.value):
            yield element
        elif isinstance(element, (ast.Tuple, ast.List)) and not indexed:
            yield from strings(element, indexed)


def fields(tree):
    """The names each class of <tree> uses outside its functions, read elsewhere as an attribute (`self.N`, `C.N`)."""
    left = [node for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
    while left:
        for child in ast.iter_child_nodes(left.pop()):
            if isinstance(child, ast.Name):
                yield child.id
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                left.append(child)


def held_elements(tree):
    """The string elements of each tuple or list of <tree> assigned to a name whose every use in the file reads one
    element (`N[0]`) or compares; a name used in any other way may be passed to a call, so its elements are left out."""
    nodes = list(ast.walk(tree))
    indexed = {id(node.value) for node in nodes
               if isinstance(node, ast.Subscript) and not isinstance(node.slice, ast.Slice)}
    compared = {id(side) for node in nodes if isinstance(node, ast.Compare) for side in [node.left, *node.comparators]}
    attributes = set(fields(tree))
    loads = [(node.id, id(node)) for node in nodes if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)]
    loads += [(node.attr, id(node)) for node in nodes if isinstance(node, ast.Attribute) and node.attr in attributes]
    used = {name for name, node in loads if node not in indexed | compared}
    read = {name for name, node in loads if node in indexed}
    for node in nodes:
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            held = [{id(element): element for name, group in bound(target, node.value) if name not in used
                     for element in strings(group, name in read)} for target in targets]
            yield from (element for key, element in held[0].items() if all(key in other for other in held))


@functools.cache
def without_held(text):
    """The Python <text> with each of its held_elements() blanked, or as it is when it does not parse."""
    try:
        with warnings.catch_warnings(action="ignore"):
            tree = ast.parse(text)
    except (SyntaxError, RecursionError):
        return text
    starts = [0]
    for line in text.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    blanked = bytearray(text)
    for element in held_elements(tree):
        start = starts[element.lineno - 1] + element.col_offset
        end = starts[element.end_lineno - 1] + element.end_col_offset
        blanked[start:end] = b" " * (end - start)
    return bytes(blanked)


def source(path, text):
    """<text>, the file <path> as stem_walk.texts reads it, or the bytes of a Python file, which that reading breaks."""
    if os.path.splitext(path)[1] != ".py":
        return text
    with open(path, "rb") as handle:
        return handle.read()


def refers(path, other):
    """Whether the file <path> imports the module of <other> or invokes its script by path."""
    stem_, ext = stem_walk.stem(other), os.path.splitext(other)[1]
    texts = (without_non_references(path, other, source(path, text)) for _, text in stem_walk.texts([path]))
    return any(importing(stem_, text) or invoking(stem_, ext, text) for text in texts)


def pairs(changed, files):
    """Each pair, in byte order, of a path in <changed> and another of <files> of its extension, each importing or
    invoking the other."""
    found = set()
    for path in changed:
        ext = os.path.splitext(path)[1]
        peers = [f for f in files if f != path and os.path.splitext(f)[1] == ext]
        for other in stem_walk.naming(stem_walk.stem(path), peers):
            if refers(other, path) and refers(path, other):
                found.add(tuple(sorted((path, other), key=os.fsencode)))
    return sorted(found, key=lambda pair: tuple(map(os.fsencode, pair)))


def main(argv):
    if len(argv) != 1 or not argv[0]:
        return entry.refuse(usage=USAGE)
    if not git.ok("rev-parse", "--verify", "--quiet", argv[0] + "^{commit}"):
        return entry.refuse("coupling: cannot resolve '%s'" % argv[0])
    os.chdir(git.out("rev-parse", "--show-toplevel"))
    files = [f for f in stem_walk.tree_files() if code(f)]
    listed = git.out("diff", "--name-only", "-z", argv[0] + "..HEAD").split("\0")
    known = set(files)
    found = pairs([p for p in listed if p in known], files)
    sys.stdout.write("".join("mutual: %s %s\n" % pair for pair in found))
    return 0 if found else 3


if __name__ == "__main__":
    entry.run(main, sys.argv[1:])
