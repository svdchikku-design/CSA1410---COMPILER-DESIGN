"""MedVM: executes the quadruples of one monitoring cycle."""
class Halt(Exception): pass
COMPARE = {"<":lambda a,b:a<b, "<=":lambda a,b:a<=b, ">":lambda a,b:a>b, ">=":lambda a,b:a>=b, "==":lambda a,b:a==b, "!=":lambda a,b:a!=b}
def run(c, state, fifo=(), limit=20000):
    """state: {name: value} or {(name, byte_offset): value}. Returns a result dictionary."""
    memory, queue, params, actions, logged = dict(state), list(fifo), [], [], []
    pc, count, status, taken = 0, 0, "ok", []
    def val(x):
        if not isinstance(x, str): return x
        return memory.get(x, 0.0 if getattr(c.temps.get(x) or (c.globals[x].type if x in c.globals else None), "kind", "") == "float" else 0)
    def divide(a, b, rem=False):
        if b == 0: raise Halt("division by zero")
        if isinstance(a, int) and isinstance(b, int):
            q = abs(a)//abs(b) * (1 if (a >= 0) == (b > 0) else -1)
            return a - b*q if rem else q
        return a / b
    try:
        while pc < len(c.code):
            if count >= limit: status = "DID NOT TERMINATE"; break
            op, a, b, r = c.code[pc]; taken.append(pc); pc += 1; count += 1
            if op == "goto": pc = r - c.base
            elif op.startswith("if"):
                if COMPARE[op[2:]](val(a), val(b)): pc = r - c.base
            elif op.startswith("unless"):
                if not COMPARE[op[6:]](val(a), val(b)): pc = r - c.base
            elif op == "jtable": pc = c.tables[b][val(a)] - c.base
            elif op == "=": memory[r] = val(a)
            elif op == "inttofloat": memory[r] = float(val(a))
            elif op == "uminus": memory[r] = -val(a)
            elif op == "+": memory[r] = val(a) + val(b)
            elif op == "-": memory[r] = val(a) - val(b)
            elif op == "*": memory[r] = val(a) * val(b)
            elif op == "/": memory[r] = divide(val(a), val(b))
            elif op == "%": memory[r] = divide(val(a), val(b), True)
            elif op in COMPARE: memory[r] = int(COMPARE[op](val(a), val(b)))
            elif op == "and": memory[r] = int(bool(val(a)) and bool(val(b)))
            elif op == "or": memory[r] = int(bool(val(a)) or bool(val(b)))
            elif op == "not": memory[r] = int(not val(a))
            elif op == "=[]": memory[r] = memory.get((a, val(b)), 0)
            elif op == "[]=": memory[(r, val(b))] = val(a)
            elif op == "&": memory[r] = ("&", a)
            elif op == "param": params.append(val(a))
            elif op == "call":
                args = params[-b:] if b else []; del params[len(params)-b:]
                if a == "read":
                    if not queue: raise Halt("sensor FIFO empty")
                    memory[r] = float(queue.pop(0))
                elif a == "oncall": memory[r] = 100 + args[0]
                elif a == "log2": logged.append(tuple(args))
                elif a == "notify": actions.append(f"notify({args[0]},{args[1]})")
                elif a == "page": actions.append(f"page({args[0]},{args[1]})")
    except Halt as h: status = f"HALT: {h}"
    return dict(status=status, count=count, actions=actions, consumed=len(fifo)-len(queue), left=queue, memory=memory, logged=logged, path=taken)
