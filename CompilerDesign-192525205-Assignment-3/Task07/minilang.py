"""MiniLang: one-pass syntax-directed translator (L-attributed) with a two-pass baseline."""
import re
from engine import Node

class _Sink(list):
    def append(self, x): pass
class Slim:
    """used when the tree is not wanted: holds only the live synthesized attributes"""
    __slots__ = ("place", "val_type", "val")
    kids = _Sink()
    lex = None
class MiniLang:
    def __init__(s, src, trace=True):
        s.t = re.findall(r"\d+\.\d+|\d+|\w+|<=|>=|==|!=|\S", src) + ["$"]
        s.i = s.nt = s.nl = 0; s.sym = {}; s.errors = []; s.code = []
        s.trace = trace; s.attrs = []; s.deps = []
    # ----- helpers -----
    def peek(s): return s.t[s.i]
    def eat(s, x=None):
        w = s.t[s.i]
        if x and w != x: raise SyntaxError(f"token {s.i+1}: expected '{x}', found '{w}'")
        s.i += 1; return w
    def newTemp(s): s.nt += 1; return f"t{s.nt}"
    def newLabel(s): s.nl += 1; return f"L{s.nl}"
    def emit(s, line): s.code.append(line)
    def node(s, sym, kids=(), lex=None):
        if s.trace: return Node(sym, kids, lex)
        n = Slim(); n.val = None
        return n
    def set(s, n, a, v, deps=()):
        """set attribute n.a = v and record what it depends on (for the dependency graph)"""
        if s.trace:
            n.val[a] = v; s.attrs.append((n, a)); s.deps += [(d, (n, a)) for d in deps]
        return (n, a)
    def error(s, m): s.errors.append(m)
    # ----- declarations -----
    def decl(s):
        d = s.node("decl"); word = s.eat(); ty = s.node("type", lex=word); d.kids.append(ty)
        s.set(ty, "lexval", word); s.set(d, "in", word, [(ty, "lexval")])
        prev = d
        while True:
            name = s.eat()
            if not re.fullmatch(r"[A-Za-z_]\w*", name): raise SyntaxError(f"identifier expected, found '{name}'")
            n = s.node("id", lex=name); d.kids.append(n)
            s.set(n, "in", word, [(prev, "in")]); prev = n
            if name in s.sym: s.error(f"duplicate declaration of '{name}'")
            else: s.sym[name] = word
            s.set(n, "entry", name, [(n, "in")])
            if s.peek() != ",": break
            s.eat(",")
        s.eat(";"); return d
    # ----- expressions (synthesized place, type) -----
    def widen(s, place, ty, want):
        if ty == "int" and want == "float":
            t = s.newTemp(); s.emit(f"{t} = inttofloat {place}"); return t
        return place
    def binary(s, sub, ops):
        left = sub()
        while s.peek() in ops:
            op = s.eat(); right = sub()
            lt, rt = left.val_type, right.val_type
            ty = "error" if "error" in (lt, rt) else "float" if "float" in (lt, rt) else "int"
            a, b = s.widen(left.place, lt, ty), s.widen(right.place, rt, ty)
            t = s.newTemp(); s.emit(f"{t} = {a} {op} {b}")
            n = s.node("expr", [left, s.node(op, lex=op), right]); s.done(n, t, ty, [left, right]); left = n
        return left
    def done(s, n, place, ty, kids=()):
        n.place, n.val_type = place, ty
        s.set(n, "type", ty, [(k, "type") for k in kids]); s.set(n, "place", place, [(k, "place") for k in kids])
        return n
    def expr(s): return s.binary(s.term, ("+", "-"))
    def term(s): return s.binary(s.factor, ("*", "/"))
    def factor(s):
        w = s.eat()
        if w == "(": e = s.expr(); s.eat(")"); return e
        if re.fullmatch(r"\d+(\.\d+)?", w): return s.done(s.node("num", lex=w), w, "float" if "." in w else "int")
        if not re.fullmatch(r"[A-Za-z_]\w*", w): raise SyntaxError(f"operand expected, found '{w}'")
        if w not in s.sym: s.error(f"undeclared variable '{w}'")
        return s.done(s.node("id", lex=w), w, s.sym.get(w, "error"))
    # ----- conditions and statements (inherited true/false/next) -----
    def cond(s, n, true, false):
        a = s.expr(); op = s.eat()
        if op not in ("<", ">", "<=", ">=", "==", "!="): raise SyntaxError(f"relational operator expected, found '{op}'")
        b = s.expr()
        ty = "float" if "float" in (a.val_type, b.val_type) else "int"
        x, y = s.widen(a.place, a.val_type, ty), s.widen(b.place, b.val_type, ty)
        c = s.node("cond", [a, s.node(op, lex=op), b])
        s.set(c, "true", true, [(n, "next")]); s.set(c, "false", false, [(n, "next")])
        s.emit(f"if {x} {op} {y} goto {true}"); s.emit(f"goto {false}"); return c
    def stmt(s, parent, nxt):
        """nxt = S.next, inherited from the parent"""
        w = s.peek()
        if w in ("int", "float"): d = s.decl(); s.set(d, "next", nxt, [(parent, "next")]); return d
        n = s.node({"if": "if", "while": "while", "{": "block"}.get(w, "assign"))
        s.set(n, "next", nxt, [(parent, "next")])
        if w == "{":
            s.eat()
            while s.peek() != "}": n.kids.append(s.sequence(n, nxt))
            s.eat()
        elif w == "if":
            s.eat(); s.eat("("); t, f = s.newLabel(), s.newLabel()
            n.kids.append(s.cond(n, t, f)); s.eat(")"); s.emit(f"{t}:")
            n.kids.append(s.stmt(n, nxt))
            if s.peek() == "else":
                s.eat(); s.emit(f"goto {nxt}"); s.emit(f"{f}:"); n.kids.append(s.stmt(n, nxt))
            else: s.emit(f"goto {nxt}"); s.emit(f"{f}:")
        elif w == "while":
            s.eat(); s.eat("("); begin, t = s.newLabel(), s.newLabel()
            s.emit(f"{begin}:"); n.kids.append(s.cond(n, t, nxt)); s.eat(")"); s.emit(f"{t}:")
            body = s.stmt(n, begin); n.kids.append(body); s.emit(f"goto {begin}")
        else:
            name = s.eat()
            if not re.fullmatch(r"[A-Za-z_]\w*", name): raise SyntaxError(f"statement expected, found '{name}'")
            if name not in s.sym: s.error(f"undeclared variable '{name}'")
            s.eat("="); e = s.expr(); s.eat(";")
            want = s.sym.get(name, "error"); place = e.place
            if want == "int" and e.val_type == "float": s.error(f"type error: cannot assign float to int '{name}'")
            else: place = s.widen(place, e.val_type, want)
            s.emit(f"{name} = {place}")
            if s.trace: n.kids = [s.node("id", lex=name), e]
        return n
    def sequence(s, parent, nxt):
        """one statement of a list: a control statement gets a fresh S.next, placed right after it"""
        if s.peek() in ("if", "while"):
            after = s.newLabel(); n = s.stmt(parent, after); s.emit(f"{after}:"); return n
        return s.stmt(parent, nxt)
    def translate(s):
        root = s.node("program"); end = "Lend"; s.set(root, "next", end)
        while s.peek() != "$": root.kids.append(s.sequence(root, end))
        s.emit(f"{end}:"); return root

class TwoPass(MiniLang):
    """baseline: pass 1 parses and stores the tree, pass 2 walks it again to translate"""
    def build(s):
        t = s.t; s.pos = 0
        def peek(): return t[s.pos]
        def eat():
            s.pos += 1; return t[s.pos-1]
        def binary(sub, ops):
            l = sub()
            while peek() in ops: o = eat(); l = ("bin", o, l, sub())
            return l
        def expr(): return binary(term, ("+","-"))
        def term(): return binary(factor, ("*","/"))
        def factor():
            w = eat()
            if w == "(": e = expr(); eat(); return e
            return ("leaf", w)
        def cond(): a = expr(); o = eat(); return (o, a, expr())
        def stmt():
            w = peek()
            if w in ("int","float"):
                eat(); names = [eat()]
                while eat() == ",": names.append(eat())
                return ("decl", w, names)
            if w == "{":
                eat(); body = []
                while peek() != "}": body.append(stmt())
                eat(); return ("block", body)
            if w == "if":
                eat(); eat(); c = cond(); eat(); a = stmt()
                if peek() == "else": eat(); return ("if", c, a, stmt())
                return ("if", c, a, None)
            if w == "while": eat(); eat(); c = cond(); eat(); return ("while", c, stmt())
            n = eat(); eat(); e = expr(); eat(); return ("assign", n, e)
        out = []
        while peek() != "$": out.append(stmt())
        return out
    def walk_expr(s, e):
        if e[0] == "leaf":
            w = e[1]
            if w[0].isdigit(): return w, "float" if "." in w else "int"
            if w not in s.sym: s.error(f"undeclared variable '{w}'")
            return w, s.sym.get(w, "error")
        a, lt = s.walk_expr(e[2]); b, rt = s.walk_expr(e[3])
        ty = "error" if "error" in (lt, rt) else "float" if "float" in (lt, rt) else "int"
        a, b = s.widen(a, lt, ty), s.widen(b, rt, ty); t = s.newTemp(); s.emit(f"{t} = {a} {e[1]} {b}"); return t, ty
    def walk_cond(s, c, true, false):
        a, at = s.walk_expr(c[1]); b, bt = s.walk_expr(c[2]); ty = "float" if "float" in (at,bt) else "int"
        a, b = s.widen(a, at, ty), s.widen(b, bt, ty); s.emit(f"if {a} {c[0]} {b} goto {true}"); s.emit(f"goto {false}")
    def walk_stmt(s, n, nxt):
        k = n[0]
        if k == "decl":
            for x in n[2]:
                if x in s.sym: s.error(f"duplicate declaration of '{x}'")
                else: s.sym[x] = n[1]
        elif k == "block":
            for c in n[1]: s.walk_seq(c, nxt)
        elif k == "if":
            t, f = s.newLabel(), s.newLabel(); s.walk_cond(n[1], t, f); s.emit(f"{t}:"); s.walk_stmt(n[2], nxt)
            s.emit(f"goto {nxt}"); s.emit(f"{f}:")
            if n[3]: s.walk_stmt(n[3], nxt)
        elif k == "while":
            begin, t = s.newLabel(), s.newLabel(); s.emit(f"{begin}:"); s.walk_cond(n[1], t, nxt); s.emit(f"{t}:")
            s.walk_stmt(n[2], begin); s.emit(f"goto {begin}")
        else:
            if n[1] not in s.sym: s.error(f"undeclared variable '{n[1]}'")
            p, ty = s.walk_expr(n[2]); want = s.sym.get(n[1], "error")
            if want == "int" and ty == "float": s.error(f"type error: cannot assign float to int '{n[1]}'")
            else: p = s.widen(p, ty, want)
            s.emit(f"{n[1]} = {p}")
    def walk_seq(s, n, nxt):
        if n[0] in ("if","while"): after = s.newLabel(); s.walk_stmt(n, after); s.emit(f"{after}:")
        else: s.walk_stmt(n, nxt)
    def translate(s):
        tree = s.build()
        for n in tree: s.walk_seq(n, "Lend")
        s.emit("Lend:"); return tree
