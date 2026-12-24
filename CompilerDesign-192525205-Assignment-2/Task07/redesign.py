"""Redesigned filter parser: iterative operator precedence, plug-in operator table, two-state recovery."""
# plug-ins add one row:   name: (binding power, right_associative)
BINARY = {"or": (1, False), "xor": (1, False), "and": (2, False)}
PREFIX = {"not": 3}
RESERVED = {"(", ")", "$"}

def parse(tokens, binary=BINARY, prefix=PREFIX, max_errors=None):
    """returns (postfix list, errors[(position, text)], max stack depth). No recursion."""
    out, ops, errors, depth = [], [], [], 0
    want_operand = True
    opened = []                                  # positions of unmatched '('
    def error(i, text):
        if not errors or errors[-1][0] != i: errors.append((i, text))
    def reduce_while(cond):
        while ops and ops[-1] != "(" and cond(ops[-1]): out.append(ops.pop())
    i, n = 0, len(tokens)
    while i < n:
        t = tokens[i]
        if want_operand:
            if t == "(": ops.append(t); opened.append(i)
            elif t in prefix: ops.append(t)
            elif t not in binary and t != ")": out.append(t); want_operand = False
            else:
                error(i, f"missing operand before '{t}'"); out.append("?"); want_operand = False
                continue                          # state has flipped, so progress is guaranteed
        else:
            if t in binary:
                p, right = binary[t]
                bp = lambda o: prefix[o] if o in prefix else binary[o][0]
                reduce_while(lambda o: bp(o) > p or (bp(o) == p and not right))
                ops.append(t); want_operand = True
            elif t == ")":
                reduce_while(lambda o: True)
                if ops: ops.pop(); opened.pop()
                else: error(i, "unmatched ')'")
            else:
                error(i, f"missing operator before '{t}'")
                reduce_while(lambda o: (prefix[o] if o in prefix else binary[o][0]) > 0)
                ops.append(next(iter(binary))); want_operand = True
                continue
        if len(ops) > depth: depth = len(ops)
        i += 1
    if want_operand: error(n, "missing operand at end")
    if opened: error(n, f"'(' opened at token {opened[-1]+1} is never closed")
    while ops:
        o = ops.pop()
        if o != "(": out.append(o)
    return out, errors[:max_errors], depth
