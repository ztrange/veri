"""coupling.sh: the pairs of code files, one changed in a range, that import or invoke each other (PRD 032.8, #4556)."""
if __name__ == "__main__": __import__("runpy").run_path(__import__("sys").path[0] + "/pycache_prefix.py")
import ast
import os
import re
import sys

import case_reader
import entry
import git
import stem_walk

USAGE = "usage: coupling.sh <branch-base>"
BLANK = b" "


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


def exhausted(pattern, repl, text):
    """<text> with <pattern> replaced by <repl> until nothing matches."""
    count = 1
    while count:
        text, count = pattern.subn(repl, text)
    return text


def placeholders(match):
    """The bytes a placeholder can stand in of the string literal <match> found: none of a plain string."""
    def braced(literal, before=b""):
        """The bytes of <literal> inside a balanced pair of braces that follows <before>, braces included."""
        spans = []
        def flatten(m):
            if m.string.endswith(before, 0, m.start()):
                spans.append(range(*m.span()))
            return b"\0" * len(m.group(0))
        exhausted(re.compile(rb"\{[^{}]*\}"), flatten, literal)
        return bytes(byte for at, byte in enumerate(literal) if any(at in span for span in spans))

    literal = match.group(0)
    if literal.startswith(b"`"):
        return braced(literal, b"$")
    if re.search(rb"\b(?:[fF][rR]?|[rR][fF])\Z", match.string[max(0, match.start() - 3):match.start()]):
        return braced(literal.replace(b"{{", b"__"))
    return b""


def condition_scan(unstrung):
    """The text of each `if` or `while` condition of <unstrung>, and the offsets that only group it."""
    conditions, grouped = [], []
    for m in re.finditer(rb"\b(?:if|while)[ \t]*\(", unstrung):
        grouping = [True]
        for at in range(m.end(), len(unstrung)):
            char = unstrung[at:at + 1]
            if char == b"(":
                opening = rb"(?:\(|(?:&&|\|\|)[ \t]*)!*\Z"
                grouping.append(grouping[-1] and bool(re.search(opening, unstrung[m.start():at])))
            elif char == b")":
                grouping.pop()
            if not grouping:
                break
            if grouping[-1]:
                grouped.append(at)
        conditions.append(unstrung[m.end():at])
    return conditions, grouped


def passed(held_names, targets, unbracketed, unstrung):
    """A match where one of <held_names>, or an alias of one, is passed whole to a call, else None."""
    def aliasing(named):
        return re.compile(targets + rb"(?:" + b"|".join(named) + rb")[ \t]*;?$", re.MULTILINE)
    names = list(held_names)
    whole = rb")(?!\w|\.(?!(?:concat|copy)\(|slice\(\))|\[(?!:\])|\s*=)"
    conditions, grouped = condition_scan(unstrung)
    for name in names:
        conditioned = rb"([\w.]+(?:[ \t]*=[ \t]*[\w.]+)*)[ \t]*=[ \t]*(?:" + name + whole
        chains = aliasing([name]).findall(unbracketed)
        for condition in conditions:
            chains += re.findall(conditioned, condition)
        for chain in chains:
            names += [alias for alias in re.findall(rb"[\w.]+", chain) if alias not in names]
    use = rb"\s*(?:\w+\.)*(?:" + b"|".join(names) + whole
    searchable = bytearray(unstrung)
    for m in aliasing(names).finditer(unbracketed):
        searchable[slice(*m.span())] = BLANK * len(m.group(0))
    for at in grouped:
        searchable[at:at + 1] = BLANK
    ternary = rb"\?\s*(?:(?:[^;\n]|\n(?=[^;()]*\)))*:)?"
    keyed = rb"[{,]\s*(?:\w+|\"\")\s*:"
    shorthand = rb"[(\[,=:?&|]\s*\{\s*(?:" + b"|".join(names) + rb")(?=\s*[,}])"
    operators = rb"[(\[,*+]|(?<![=!<>])=|\.{3}|" + ternary + rb"|" + keyed + rb"|\|\||&&|\b(?:else|or|and|await)\b"
    return re.search(rb"(?:" + operators + rb")" + use + rb"|" + shorthand, searchable)


def handed_parts(node):
    """The sub-expressions of <node> whose values it may hand on whole: all but one it only tests, compares, negates,
    formats or reads an element of."""
    if isinstance(node, (ast.Compare, ast.UnaryOp, ast.JoinedStr)):
        return
    if isinstance(node, ast.Subscript) and ast.unparse(node.slice) != ":":
        return
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "copy":
        yield node.func.value
    tested = {ast.IfExp: "test", ast.comprehension: "ifs"}
    for field, value in ast.iter_fields(node):
        if field != tested.get(type(node)):
            yield from (part for part in (value if isinstance(value, list) else [value]) if isinstance(part, ast.AST))


def handed(node):
    """The names and attributes the expression <node> hands on whole, an attribute also as `.` and its own name."""
    waiting = [node]
    while waiting:
        part = waiting.pop()
        if not isinstance(part, (ast.Name, ast.Attribute)):
            waiting.extend(handed_parts(part))
        elif isinstance(part.ctx, ast.Load):
            yield ast.unparse(part)
            if isinstance(part, ast.Attribute):
                yield "." + part.attr


def bound(node):
    """The (target, value) expression pairs that the assignment, `:=` or parameter defaults <node> binds."""
    if isinstance(node, ast.arguments):
        positional = node.posonlyargs + node.args
        defaulted = positional[len(positional) - len(node.defaults):] + node.kwonlyargs
        for parameter, value in zip(defaulted, node.defaults + node.kw_defaults, strict=False):
            if value:
                yield ast.Name(parameter.arg), value
    elif isinstance(node, ast.Assign):
        for target in node.targets:
            if isinstance(target, ast.Tuple) and isinstance(node.value, ast.Tuple):
                yield from zip(target.elts, node.value.elts, strict=False)
            else:
                yield target, node.value
    elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) and node.value:
        yield node.target, node.value


def in_class_scope(statements):
    """Each of <statements>, and each node under a compound statement among them that opens no scope."""
    for statement in statements:
        yield statement
        if isinstance(statement, (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.ExceptHandler,
                                  ast.Match, ast.match_case, ast.TryStar)):
            yield from in_class_scope(ast.iter_child_nodes(statement))


def looped(node):
    """The (target, iterable, whether it is written out as a tuple or list) of the loop or comprehension <node>."""
    if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
        written = isinstance(node.iter, (ast.Tuple, ast.List))
        for target in ast.walk(node.target) if written else [node.target]:
            yield target, node.iter, written


def tree_facts(tree):
    """The bindings of <tree>, each (target, names handed to it, whether a class attribute, whether only the elements of
    a held list are bound), and the names its calls receive whole."""
    nodes = list(ast.walk(tree))
    classed = {id(statement) for node in nodes if isinstance(node, ast.ClassDef)
               for statement in in_class_scope(node.body)}
    bindings = [(ast.unparse(target), set(handed(value)), id(node) in classed, False)
                for node in nodes for target, value in bound(node)]
    bindings += [(ast.unparse(target), set(handed(value)), False, not written)
                 for node in nodes for target, value, written in looped(node)]
    received = {name for node in nodes if isinstance(node, ast.Call)
                for argument in node.args + [k.value for k in node.keywords] for name in handed(argument)}
    return bindings, received


def passed_in_tree(held_names, nested, facts):
    """Whether one of <held_names>, or an alias or class attribute form of one, is passed whole to a call by <facts>, a
    loop over a list that is <nested> handing on a list too."""
    bindings, received = facts
    names, grown = set(), set(held_names)
    while grown - names:
        names |= grown
        for target, values, classed, elements in bindings:
            if values & names and (nested or not elements):
                grown.add(target)
            if classed and target in names:
                grown.add("." + target)
    return bool(names & received)


def parsed(text):
    """The syntax tree of the Python source <text>, or None when it does not parse."""
    try:
        return ast.parse(text)
    except SyntaxError:
        return None


def listed(node):
    """The literals under <node> in a tuple or list, outside any call, subscript or dict, each with whether that tuple
    or list is itself in one."""
    waiting = [(node, 0)]
    while waiting:
        part, depth = waiting.pop()
        if isinstance(part, ast.Constant) and depth:
            yield part, depth > 1
        if not isinstance(part, (ast.Call, ast.Subscript, ast.Dict)):
            depth += isinstance(part, (ast.Tuple, ast.List))
            waiting.extend((child, depth) for child in ast.iter_child_nodes(part))


def without_listed(text, tree):
    """The Python source <text>, parsed as <tree>, with each literal invoking() skips blanked."""
    starts = [0]
    for line in text.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    blanked = bytearray(text)
    facts = tree_facts(tree)
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            continue
        targets = {}
        for target, value in bound(node):
            targets.setdefault(value, []).append(target)
        for value, names in targets.items():
            for held, nested in listed(value):
                if all(isinstance(n, ast.Name) for n in names) and not passed_in_tree(
                        [n.id for n in names], nested, facts):
                    start = starts[held.lineno - 1] + held.col_offset
                    end = starts[held.end_lineno - 1] + held.end_col_offset
                    blanked[start:end] = BLANK * (end - start)
    return bytes(blanked)


def without_held_names(uncommented, string):
    """<uncommented> with each tuple or list whose names invoking() skips blanked; <string> matches a literal."""
    group = re.compile(rb"[(\[][^()\[\]]*[)\]]")
    declared = rb"^[ \t]*(?:(?:export[ \t]+)?(?:const|let|var)[ \t]+)?"
    valued = rb"(?::[\w.!, |<>\"']+)?[ \t]*=[ \t]*"
    held = re.compile(declared + rb"(\w+(?:[ \t]*=[ \t]*\w+)*)" + valued + rb"(~+)", re.MULTILINE)
    targets = declared + rb"([\w.]+(?:[ \t]*=[ \t]*[\w.]+)*)" + valued
    kept_spans = []
    def flatten(m):
        if not re.match(rb"[\w)\]!]", m.string[m.start() - 1:m.start()]):
            return b"~" * len(m.group(0))
        kept_spans.append(slice(*m.span()))
        return b"!" * len(m.group(0))
    unescaped = re.sub(rb"\\.", b"__", uncommented)
    unstrung = re.sub(rb'"{3}[\s\S]*?"{3}|' + rb"'{3}[\s\S]*?'{3}|" + string,
                      lambda m: b'""' + placeholders(m), unescaped)
    unbracketed = exhausted(group, lambda m: b"!" * len(m.group(0)), unstrung)
    flat = exhausted(group, flatten, re.sub(string, lambda m: re.sub(rb"[()\[\]]", b"_", m.group(0)), unescaped))
    argued = bytearray(uncommented)
    for m in held.finditer(flat.replace(b"\\\n", b"  ")):
        names = re.findall(rb"\w+", m.group(1))
        if not passed(names, targets, unbracketed, unstrung):
            argued[slice(*m.span(2))] = BLANK * len(m.group(2))
    for span in kept_spans:
        argued[span] = uncommented[span]
    return argued


def without_comments(string, ext, text):
    """<text> less its comments; <string> matches a literal, kept whole."""
    # A string literal closed on its own line, kept whole so a comment marker inside it opens nothing, or a comment
    # opened at a line's start or after whitespace, never mid-word (a URL's `://`, a shell `${x//a/b}`, `${0%/*}` or
    # `lib/*`): a `#` line, or, outside Python, whose `//` is floor division and which has no `/* */`, a `//` line or a
    # `/* */` across lines.
    comments = {True: re.compile(string + rb"|(?<!\S)(?:#.*|//.*|/\*[\s\S]*?\*/)"),
                False: re.compile(string + rb"|(?<!\S)#.*")}
    return comments[ext != ".py"].sub(lambda m: m.group(1) or b"", text)


def unquoted_path(name, uncommented):
    """Whether a line of <uncommented> holds <name> after a `/` outside any quote."""
    unquoted = re.compile(rb"/" + name + rb"(?=[\s;|&)]|$)")
    return any(not (line[:m.start()].count(b"'") % 2 or line[:m.start()].count(b'"') % 2)
               for line in uncommented.splitlines() for m in unquoted.finditer(line))


def path_matched(stem_, ext, uncommented, argued):
    """Whether <uncommented>, or <argued> for a bare name, holds a path form of the script <stem_> that runs it."""
    word = re.escape(os.fsencode(stem_))
    name = word + rb"\.(?:" + b"|".join(re.escape(e) for e in {b"sh", b"py", os.fsencode(ext.lstrip("."))} if e) + rb")"
    pathed = re.compile(rb"(['\"])[^'\"\n]*/" + name + rb"\1")
    bare = re.compile(rb"[(\[,][ \t]*(['\"])" + name + rb"\1")
    if pathed.search(uncommented) or bare.search(argued) or re.search(rb"/" + word + rb"['\"]", uncommented):
        return True
    return unquoted_path(name, uncommented)


def invoking(stem_, ext, text):
    """Whether <text> runs the script <stem_> by path, its name ending in `.sh`, `.py` or <ext>.

    A path runs it: a whole string literal holding a `/`, an unquoted path ending a word outside any quote on its line,
    or an extensionless one closing a quoted module path. So does the bare name as an argument, after `(`, `[` or `,`.

    A bare name in a tuple or list that is only held runs nothing. Held is: the value of an assignment to a name or a
    chain of names (in Python any such statement; elsewhere a line, or a `const`, `let` or `var` declaration, exported
    or not), and that name never passed whole to a call. Inside that tuple or list, a name in a call, a subscript or a
    Python dict is not held. A shell file, <ext> `.sh`, `.bash` or empty, holds nothing.

    A name is passed whole when it, an alias of it (`M = N`) or, for a class attribute, `x.N` reaches a call's argument,
    by itself, by `[:]` or by `copy()`, or through a loop over a tuple or list written out or one nested in it. One
    element (`N[0]`), another attribute or method, a comparison, a negation, a condition and a formatted string pass
    nothing. Python that parses is read on its tree. Any other text is read by patterns: the name stands after an
    operator, a bracket, a key or a word that hands it on, outside a string (but in a `{}` of an f-string or a `${}` of
    a backquoted one) and outside the condition of an `if` or `while`; `concat(` and `slice()` pass it too.

    A name inside a comment (only `#` when <ext> is `.py`, since pairs() reads <text> from a file of <ext>'s language)
    or a longer string (`"x.sh: ..."`), or a bare name after `=` or an operator (a `who="x.sh"` label, a
    `"x.py" in command` test), runs nothing."""
    string = rb"(\"[^\"\n]*\"|'[^'\n]*'|`[^`\n]*`)"
    uncommented = without_comments(string, ext, text)
    tree = parsed(text) if ext == ".py" else None
    if ext in (".sh", ".bash", ""):
        argued = uncommented
    elif tree is None:
        argued = without_held_names(uncommented, string)
    else:
        argued = without_comments(string, ext, without_listed(text, tree))
    return path_matched(stem_, ext, uncommented, argued)


def without_non_references(path, other, text):
    """<text> of the file <path> less each `import type ... from`, `export type ... from` and `import { type ... } from`
    (every name typed) statement, and each quoted relative path that does not resolve to <other> with the
    `import ... from` or `import ... = require(` clause before it."""
    def kept(m):
        target = os.path.normpath(os.path.join(os.path.dirname(path), os.fsdecode(m.group(2))))
        target, named, bare = (stem_walk.underscored(n) for n in (target, other, os.path.splitext(other)[0]))
        emitted = {".ts": (".js",), ".tsx": (".js", ".jsx"), ".mts": (".mjs",), ".cts": (".cjs",)}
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
    return relative.sub(kept, type_only.sub(b"", text))


def refers(path, other):
    """Whether the file <path> imports the module of <other> or invokes its script by path."""
    stem_, ext = stem_walk.stem(other), os.path.splitext(other)[1]
    texts = (without_non_references(path, other, text) for _, text in stem_walk.texts([path]))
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
