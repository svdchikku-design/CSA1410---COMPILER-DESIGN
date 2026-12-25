"""Scanner: returns (kind, text, line)."""
import re
KEYWORDS = {"int","float","char","boolean","record","proc","if","else","while","for","break","switch","case","default",
            "and","or","not","true","false","call","return"}
PATTERN = re.compile(r"(?P<ws>[ \t\r]+)|(?P<nl>\n)|(?P<comment>//[^\n]*)|(?P<fnum>\d+\.\d+)|(?P<inum>\d+)|(?P<id>[A-Za-z_]\w*)|(?P<op><=|>=|==|!=|[-+*/%=<>(){}\[\];,.:&])|(?P<bad>.)")
class CompileError(Exception):
    def __init__(self, line, message):
        super().__init__(f"line {line}: {message}"); self.line = line
def scan(source):
    tokens, line = [], 1
    for m in PATTERN.finditer(source):
        kind, text = m.lastgroup, m.group()
        if kind == "nl": line += 1
        elif kind in ("ws","comment"): pass
        elif kind == "bad": raise CompileError(line, f"illegal character '{text}'")
        else:
            if kind == "id" and text in KEYWORDS: kind = "kw"
            tokens.append((kind, text, line))
    tokens.append(("eof", "<eof>", line))
    return tokens
