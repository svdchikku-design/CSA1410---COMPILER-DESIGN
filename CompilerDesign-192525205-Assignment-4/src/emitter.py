"""Emitter and backpatcher."""
from output import format_quad
class Emitter:
    # ------------------------------------------------ emitter and backpatcher
    def nextquad(self): return self.base + len(self.code)
    def emit(self, op, a1=None, a2=None, res=None):
        self.code.append([op, a1, a2, res]); return self.nextquad() - 1
    def newtemp(self, type):
        t = f"t{len(self.temps)+1}"; self.temps[t] = type; return t
    def backpatch(self, items, target, why):
        if not items: return
        if why == self.skip_patch: self.skip_patch = None; self.patch_log.append(("SKIPPED", why, list(items), target, None, None)); return
        before = self.listing()
        for i in items: self.code[i - self.base][3] = target
        self.patch_log.append(("patch", why, list(items), target, before, self.listing()))
