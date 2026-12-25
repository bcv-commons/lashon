"""S-expressions of the kit language: numbers, ?variables, names, lists; ';' starts a comment line."""
import re
TOK = re.compile(r"""\s*(?:(;[^\n]*)|([()])|("(?:[^"\\]|\\.)*")|([^\s()]+))""")

def parse(text):
    """All top-level expressions; a comment line directly before an expression is kept as its note."""
    out, stack, note = [], [], []
    for m in TOK.finditer(text):
        com, par, st, atom = m.groups()
        if com is not None:
            if not stack: note.append(com[1:].strip())
            continue
        if par == "(":
            stack.append([])
        elif par == ")":
            done = stack.pop()
            if stack: stack[-1].append(done)
            else: out.append((done, " ".join(note))); note = []
        else:
            v = st[1:-1] if st is not None else int(atom) if re.fullmatch(r"-?\d+", atom) else atom
            stack[-1].append(v)
    assert not stack, "unbalanced"
    return out

def dump(x):
    return "(" + " ".join(dump(y) for y in x) + ")" if isinstance(x, list) else str(x)
