"""Types and symbol tables (hash tables)."""
from dataclasses import dataclass, field
@dataclass
class Type:
    kind: str                      # int float char boolean array record pointer
    width: int
    elem: "Type" = None
    size: int = 0
    fields: dict = None
    name: str = ""
    def expr(self):
        if self.kind == "array": return f"array({self.size}, {self.elem.expr()})"
        if self.kind == "record": return "record(" + ", ".join(f"{n}: {e.type.expr()}" for n, e in self.fields.items()) + ")"
        if self.kind == "pointer": return f"pointer({self.elem.expr()})"
        return "integer" if self.kind == "int" else self.kind
    def needs_alignment(self):
        t = self
        while t.kind == "array": t = t.elem
        return t.kind == "float"
INT, FLOAT, CHAR, BOOLEAN = Type("int",4), Type("float",8), Type("char",1), Type("boolean",1)
BASIC = {"int": INT, "float": FLOAT, "char": CHAR, "boolean": BOOLEAN}
@dataclass
class Entry:
    name: str
    type: Type
    offset: int
    scope: str
@dataclass
class Procedure:
    name: str
    params: list                   # [(name, Type)]
    result: Type = None
