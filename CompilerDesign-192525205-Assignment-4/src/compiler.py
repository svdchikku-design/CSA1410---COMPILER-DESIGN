"""VitalScript front end: recursive-descent parser with syntax-directed actions, emitter and backpatcher."""
from lexer import scan, CompileError
from symbols import *
from emitter import Emitter
from output import format_quad

CONSTANTS = {"SPO2": 2, "STATION": 1}
NEGATE = {"<":">=", "<=":">", ">":"<=", ">=":"<", "==":"!=", "!=":"=="}

class Value:
    def __init__(self, place, type): self.place, self.type = place, type
class Cond:
    def __init__(self, truelist, falselist): self.truelist, self.falselist = truelist, falselist

class Compiler(Emitter):
    def __init__(self, source, version="v2", align=False, numeric_bool=False, switch="seq", require_default=True,
                 arg_order="ltr", start=0, skip_patch=None, faulty_while=False, tail_pad=False):
        self.tokens, self.pos = scan(source), 0
        self.version, self.align, self.numeric, self.switch_kind = version, align, numeric_bool, switch
        self.require_default, self.arg_order, self.base = require_default, arg_order, start
        self.skip_patch, self.faulty_while, self.tail_pad = skip_patch, faulty_while, tail_pad
        self.reductions, self.queue_log = [], []
        self.code, self.temps, self.tables = [], {}, {}
        self.globals, self.records, self.procs = {}, {}, {}
        self.offset, self.padding = 0, 0
        self.breaks, self.cond_spans, self.decl_trace, self.patch_log, self.warnings = [], [], [], [], []
    # ------------------------------------------------ tokens
    def peek(self, k=0): return self.tokens[self.pos+k][1]
    def line(self): return self.tokens[self.pos][2]
    def take(self, expected=None):
        kind, text, line = self.tokens[self.pos]
        if expected and text != expected: raise CompileError(line, f"syntax error: expected '{expected}', found '{text}'")
        self.pos += 1; return text
    def name(self):
        if self.tokens[self.pos][0] != "id": raise CompileError(self.line(), f"syntax error: identifier expected, found '{self.peek()}'")
        return self.take()
    def error(self, message, line=None): raise CompileError(line or self.line(), message)
    def widen(self, v, to):
        if v.type == INT and to == FLOAT:
            t = self.newtemp(FLOAT); self.emit("inttofloat", v.place, None, t); return Value(t, FLOAT)
        return v
    def listing(self): return "\n".join(format_quad(self.base+i, q, self.tables) for i, q in enumerate(self.code))
    # ------------------------------------------------ declarations
    def declare(self, table, name, type, scope, line):
        if name in table or (scope == "global" and name in self.procs): self.error(f"duplicate declaration of '{name}'", line)
        if scope == "global": off = self.offset
        else: off = sum(e.type.width for e in table.values()) if not table else max(e.offset + e.type.width for e in table.values())
        if self.align and type.needs_alignment() and off % 8:
            pad = 8 - off % 8; self.decl_trace.append(f"align {name}: {pad} padding bytes"); off += pad; self.padding += pad
        table[name] = Entry(name, type, off, scope)
        self.decl_trace.append(f"enter({name}, {type.expr() if type.kind!='record' else type.name}, {off}) in {scope}; offset {off} -> {off+type.width}")
        if scope == "global": self.offset = off + type.width
    def base_type(self):
        word = self.take()
        if word in BASIC: t = BASIC[word]
        elif word in self.records: t = self.records[word]
        else: self.error(f"unknown type name '{word}'")
        while self.peek() == "*": self.take(); t = Type("pointer", 4, elem=t)
        self.decl_trace.append(f"T -> {word}: t = {t.name or t.expr()}, w = {t.width}")
        return t
    def dimensions(self, t):
        sizes = []
        while self.peek() == "[":
            self.take()
            if self.tokens[self.pos][0] != "inum": self.error("array size must be an integer constant")
            n = int(self.take()); self.take("]")
            if n <= 0: self.error("array size must be positive")
            sizes.append(n)
        for n in reversed(sizes): t = Type("array", n*t.width, elem=t, size=n)
        return t
    def declarators(self, base, table, scope):
        while True:
            line = self.line(); n = self.name()
            self.declare(table, n, self.dimensions(base), scope, line)
            if self.peek() != ",": break
            self.take()
        self.take(";")
    def record_decl(self):
        self.take("record"); line = self.line(); rname = self.name(); self.take("{")
        if rname in self.records: self.error(f"duplicate record type '{rname}'", line)
        fields = {}
        while self.peek() != "}": self.declarators(self.base_type(), fields, f"record {rname}")
        self.take("}"); self.take(";")
        if not fields: self.error(f"record '{rname}' has no fields", line)
        width = max(e.offset + e.type.width for e in fields.values())
        if self.tail_pad and width % 8 and any(e.type.needs_alignment() for e in fields.values()): width += 8 - width % 8
        self.records[rname] = Type("record", width, fields=fields, name=rname)
        self.decl_trace.append(f"record {rname}: width {width}")
    def proc_decl(self):
        self.take("proc"); result = None
        if self.peek(1) != "(": result = self.base_type()
        line = self.line(); pname = self.name(); self.take("("); params = []
        while self.peek() != ")":
            t = self.base_type(); n = self.name(); params.append((n, self.dimensions(t)))
            if self.peek() == ",": self.take()
        self.take(")"); self.take(";")
        if pname in self.procs or pname in self.globals: self.error(f"duplicate declaration of '{pname}'", line)
        self.procs[pname] = Procedure(pname, params, result)
        self.decl_trace.append(f"enter procedure {pname}({', '.join(t.expr() for _,t in params)}) -> {result.expr() if result else 'void'}")
    def starts_declaration(self):
        w = self.peek()
        return w in BASIC or w in ("record","proc") or w in self.records or (self.tokens[self.pos][0]=="id" and self.tokens[self.pos+1][0]=="id")
    # ------------------------------------------------ program
    def compile(self):
        while self.peek() != "<eof>" and self.starts_declaration():
            if self.peek() == "record": self.record_decl()
            elif self.peek() == "proc": self.proc_decl()
            else: self.declarators(self.base_type(), self.globals, "global")
        pending = []
        while self.peek() != "<eof>":
            self.backpatch(pending, self.nextquad(), "statement list"); pending = self.statement()
        self.backpatch(pending, self.nextquad(), "end of rule")
        return self
    # ------------------------------------------------ statements (each returns S.nextlist)
    def statement(self):
        w = self.peek()
        if w == "{":
            self.take(); pending = []
            while self.peek() != "}":
                self.backpatch(pending, self.nextquad(), "statement list"); pending = self.statement()
            self.take("}"); return pending
        if w == "if": return self.if_statement()
        if w == "while": return self.while_statement()
        if w == "for": return self.for_statement()
        if w == "switch": return self.switch_statement()
        if w == "break":
            line = self.line(); self.take(); self.take(";")
            if not self.breaks: self.error("break outside loop / switch", line)
            self.breaks[-1].append(self.emit("goto")); return []
        if w == ";": self.take(); return []
        if w == "call": self.take(); w = self.peek()
        if self.tokens[self.pos][0] == "id" and self.peek(1) == "(":
            self.call(self.take(), want_value=False); self.take(";"); return []
        self.assignment(); self.take(";"); return []
    def condition(self):
        start = self.nextquad(); c = self.to_cond(self.or_expr())
        self.cond_spans.append((start, self.nextquad())); return c
    def if_statement(self):
        self.take("if"); self.take("("); B = self.condition(); self.take(")")
        M1 = self.nextquad(); S1 = self.statement()
        if self.peek() != "else":
            self.backpatch(B.truelist, M1, "if true")
            return B.falselist + S1
        self.take("else")
        N = [self.emit("goto")]; M2 = self.nextquad(); S2 = self.statement()
        self.backpatch(B.truelist, M1, "if true"); self.backpatch(B.falselist, M2, "if false")
        return S1 + N + S2
    def while_statement(self):
        self.take("while"); M1 = self.nextquad(); self.take("("); B = self.condition(); self.take(")")
        M2 = self.nextquad(); self.breaks.append([]); S1 = self.statement(); broke = self.breaks.pop()
        if self.faulty_while:                       # the colleague's production of Task 5.5
            self.backpatch(B.truelist, M1, "while true"); self.backpatch(S1, M2, "while body")
            self.emit("goto", res=M1); return B.falselist
        self.backpatch(B.truelist, M2, "while true"); self.backpatch(S1, M1, "while body")
        self.emit("goto", res=M1)
        return B.falselist + broke
    def for_statement(self):
        self.take("for"); self.take("("); self.assignment(); self.take(";")
        M1 = self.nextquad(); B = self.condition(); self.take(";")
        M2 = self.nextquad(); self.assignment(); self.take(")"); self.emit("goto", res=M1)
        M3 = self.nextquad(); self.breaks.append([]); S1 = self.statement(); broke = self.breaks.pop()
        self.backpatch(B.truelist, M3, "for true"); self.backpatch(S1, M2, "for body"); self.emit("goto", res=M2)
        return B.falselist + broke
    def switch_statement(self):
        line = self.line(); self.take("switch"); self.take("("); E = self.value(self.or_expr()); self.take(")")
        if E.type != INT: self.error("switch selector must be int", line)
        t = self.newtemp(INT); self.emit("=", E.place, None, t)      # selector evaluated exactly once
        to_tests = [self.emit("goto")]
        self.take("{"); cases, default, falls = {}, None, []
        self.breaks.append([])
        while self.peek() != "}":
            cline = self.line()
            if self.peek() == "case":
                self.take(); sign = -1 if self.peek() == "-" else 1
                if sign < 0: self.take()
                v = sign*int(self.take()); self.take(":")
                if v in cases: self.error(f"duplicate case label {v}", cline)
                cases[v] = self.nextquad()
            else:
                self.take("default"); self.take(":")
                if default is not None: self.error("duplicate default label", cline)
                default = self.nextquad()
            pending = falls
            while self.peek() not in ("case","default","}"):
                self.backpatch(pending, self.nextquad(), "statement list"); pending = self.statement()
            falls = pending                        # fall through into the next label
        self.take("}"); exits = self.breaks.pop()
        if default is None:
            if self.require_default: self.error("switch has no default: an unexpected value would be silent", line)
            self.warnings.append(f"line {line}: switch has no default")
        exits += falls + [self.emit("goto")]
        self.backpatch(to_tests, self.nextquad(), "switch dispatch")
        self.dispatch(t, cases, default, exits)
        return exits
    def dispatch(self, t, cases, default, exits):
        def to_default():
            j = self.emit("goto", res=default)
            if default is None: exits.append(j)
        labels = sorted(cases)
        if self.switch_kind == "seq" or not labels:
            for v in cases: self.emit("if==", t, v, cases[v])
            to_default()
        elif self.switch_kind == "binary":
            def search(lo, hi):
                if lo > hi: to_default(); return
                mid = (lo+hi)//2; v = labels[mid]
                self.emit("if==", t, v, cases[v])
                if lo == hi: to_default(); return
                left = [self.emit("if<", t, v)]
                search(mid+1, hi)
                self.backpatch(left, self.nextquad(), "binary left"); search(lo, mid-1)
            search(0, len(labels)-1)
        else:
            low, high = labels[0], labels[-1]; u = self.newtemp(INT); self.emit("-", t, low, u)
            out = [self.emit("if<", u, 0), self.emit("if>", u, high-low)]
            tname = f"jt{len(self.tables)+1}"
            self.tables[tname] = [cases.get(low+k, default) for k in range(high-low+1)]
            self.emit("jtable", u, tname)
            self.backpatch(out, self.nextquad(), "range check"); to_default()
            if default is None:                    # holes in the table leave the switch
                hole = self.nextquad()-1
                self.tables[tname] = [hole if x is None else x for x in self.tables[tname]]
    # ------------------------------------------------ assignment
    def lvalue(self):
        """returns (kind, base, offset_place, type)"""
        line = self.line(); n = self.name()
        if n not in self.globals: self.error(f"undeclared identifier '{n}'", line)
        e = self.globals[n]; t = e.type
        if self.peek() == "[":
            index, dims = None, t
            while self.peek() == "[":
                self.take()
                if dims.kind != "array": self.error(f"'{n}' has too many subscripts", line)
                E = self.value(self.or_expr()); self.take("]")
                if E.type != INT: self.error("array subscript must be int", line)
                if index is None: index = E.place
                else:
                    a = self.newtemp(INT); self.emit("*", index, dims.size, a)
                    b = self.newtemp(INT); self.emit("+", a, E.place, b); index = b
                dims = dims.elem
            if dims.kind == "array": self.error(f"'{n}' needs more subscripts", line)
            off = self.newtemp(INT); self.emit("*", index, dims.width, off)
            return "indexed", n, off, dims
        if self.peek() == ".":
            self.take(); f = self.name()
            if t.kind != "record": self.error(f"'{n}' is not a record", line)
            if f not in t.fields: self.error(f"record has no field '{f}'", line)
            return "indexed", n, t.fields[f].offset, t.fields[f].type
        if t.kind in ("array","record"): self.error(f"'{n}' cannot be used without a subscript or field", line)
        return "simple", n, None, t
    def assignment(self):
        line = self.line(); kind, base, off, type = self.lvalue(); self.take("=")
        E = self.value(self.or_expr())
        if type == INT and E.type == FLOAT: self.error("type error: float assigned to int", line)
        E = self.widen(E, type)
        if kind == "simple": self.emit("=", E.place, None, base)
        else: self.emit("[]=", E.place, off, base)
    # ------------------------------------------------ expressions
    def value(self, x):
        if isinstance(x, Cond): self.error("boolean expression used where a value is required")
        return x
    def to_cond(self, x):
        if isinstance(x, Cond): return x
        if x.type != BOOLEAN: self.error("condition must be boolean")
        return Cond([self.emit("if!=", x.place, 0)], [self.emit("goto")])
    def note(self, production, b): self.reductions.append(f"{production:<30} truelist={b.truelist} falselist={b.falselist}")
    def or_expr(self):
        x = self.and_expr()
        while self.peek() == "or":
            self.take()
            if self.numeric:
                y = self.and_expr(); t = self.newtemp(BOOLEAN); self.emit("or", x.place, y.place, t); x = Value(t, BOOLEAN); continue
            B1 = self.to_cond(x); M = self.nextquad(); B2 = self.to_cond(self.and_expr())
            self.backpatch(B1.falselist, M, "or: B1 false"); x = Cond(B1.truelist + B2.truelist, B2.falselist)
            self.note(f"B -> B1 or M B2   (M.quad={M})", x)
        return x
    def and_expr(self):
        x = self.not_expr()
        while self.peek() == "and":
            self.take()
            if self.numeric:
                y = self.not_expr(); t = self.newtemp(BOOLEAN); self.emit("and", x.place, y.place, t); x = Value(t, BOOLEAN); continue
            B1 = self.to_cond(x); M = self.nextquad(); B2 = self.to_cond(self.not_expr())
            self.backpatch(B1.truelist, M, "and: B1 true"); x = Cond(B2.truelist, B1.falselist + B2.falselist)
            self.note(f"B -> B1 and M B2  (M.quad={M})", x)
        return x
    def not_expr(self):
        if self.peek() != "not": return self.relation()
        self.take(); x = self.not_expr()
        if self.numeric:
            t = self.newtemp(BOOLEAN); self.emit("not", x.place, None, t); return Value(t, BOOLEAN)
        B = self.to_cond(x); r = Cond(B.falselist, B.truelist); self.note("B -> not B1", r); return r
    def relation(self):
        x = self.sum_expr()
        if self.peek() not in NEGATE: return x
        op = self.take(); x = self.value(x); y = self.value(self.sum_expr())
        common = FLOAT if FLOAT in (x.type, y.type) else INT
        x, y = self.widen(x, common), self.widen(y, common)
        if self.numeric:
            t = self.newtemp(BOOLEAN); self.emit(op, x.place, y.place, t); return Value(t, BOOLEAN)
        r = Cond([self.emit("if"+op, x.place, y.place)], [self.emit("goto")]); self.note(f"B -> E1 {op} E2", r); return r
    def arithmetic(self, op, x, y):
        x, y = self.value(x), self.value(y)
        if x.type == BOOLEAN or y.type == BOOLEAN: self.error("boolean used in arithmetic")
        if op == "%":
            if (x.type, y.type) != (INT, INT): self.error("'%' is defined only on int")
            common = INT
        elif op == "/" and self.version == "v2": common = FLOAT          # CR-17
        else: common = FLOAT if FLOAT in (x.type, y.type) else INT
        x, y = self.widen(x, common), self.widen(y, common)
        t = self.newtemp(common); self.emit(op, x.place, y.place, t); return Value(t, common)
    def sum_expr(self):
        x = self.term()
        while self.peek() in ("+","-"):
            op = self.take(); x = self.arithmetic(op, x, self.term())
        return x
    def term(self):
        x = self.unary()
        while self.peek() in ("*","/","%"):
            op = self.take(); x = self.arithmetic(op, x, self.unary())
        return x
    def unary(self):
        if self.peek() == "-":
            self.take(); x = self.value(self.unary()); t = self.newtemp(x.type); self.emit("uminus", x.place, None, t); return Value(t, x.type)
        return self.primary()
    def primary(self):
        kind, text, line = self.tokens[self.pos]
        if text == "(":
            self.take(); x = self.or_expr(); self.take(")"); return x
        if kind == "inum": self.take(); return Value(int(text), INT)
        if kind == "fnum": self.take(); return Value(float(text), FLOAT)
        if text in ("true","false"):
            self.take()
            if self.numeric: return Value(1 if text == "true" else 0, BOOLEAN)
            j = [self.emit("goto")]; return Cond(j, []) if text == "true" else Cond([], j)
        if kind != "id": self.error(f"syntax error: operand expected, found '{text}'")
        if self.peek(1) == "(": return self.call(self.take(), want_value=True)
        if text in CONSTANTS and text not in self.globals: self.take(); return Value(CONSTANTS[text], INT)
        k, base, off, type = self.lvalue()
        if k == "simple": return Value(base, type)
        t = self.newtemp(type); self.emit("=[]", base, off, t); return Value(t, type)
    # ------------------------------------------------ procedure calls
    def call(self, pname, want_value):
        line = self.line()
        if pname not in self.procs: self.error(f"undeclared procedure '{pname}'", line)
        proc = self.procs[pname]; self.take("("); queue, chunks = [], []
        while self.peek() != ")":
            start = len(self.code); n = self.peek()
            if n in self.globals and self.globals[n].type.kind == "array" and self.peek(1) in (",", ")"):
                self.take(); t = self.newtemp(Type("pointer",4,elem=self.globals[n].type.elem)); self.emit("&", n, None, t)
                queue.append(Value(t, self.globals[n].type))
            else: queue.append(self.value(self.or_expr()))
            chunks.append(self.code[start:]); self.queue_log.append(f"{pname}: queue <- {queue[-1].place}   [{', '.join(str(a.place) for a in queue)}]")
            if self.peek() == ",": self.take()
        self.take(")")
        if len(queue) != len(proc.params):
            self.error(f"wrong number of arguments to '{pname}' ({len(queue)} instead of {len(proc.params)})", line)
        for i, ((_, ptype), arg) in enumerate(zip(proc.params, queue)):
            if ptype.kind == "array":
                if arg.type.kind != "array" or arg.type.expr() != ptype.expr(): self.error(f"argument {i+1} of '{pname}' must be {ptype.expr()}", line)
            elif ptype == INT and arg.type != INT: self.error(f"argument {i+1} of '{pname}' must be int", line)
        if self.arg_order == "rtl" and chunks:     # evaluate the last argument first (no jumps inside values)
            total = sum(len(c) for c in chunks)
            if total: self.code[-total:] = [q for c in reversed(chunks) for q in c]
        for i, ((_, ptype), arg) in enumerate(zip(proc.params, queue)):
            if ptype == FLOAT: queue[i] = self.widen(arg, FLOAT)
        for arg in queue: self.emit("param", arg.place)
        if want_value:
            if proc.result is None: self.error(f"'{pname}' returns no value", line)
            t = self.newtemp(proc.result); self.emit("call", pname, len(queue), t); return Value(t, proc.result)
        self.emit("call", pname, len(queue))

