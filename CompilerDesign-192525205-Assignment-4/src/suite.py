from compiler import Compiler
import medvm
from testcases import *
def run_case(c, tc):
    s, fifo = state(tc); return medvm.run(c, s, fifo)
def verdict(r, tc):
    valid, avg, mp, level, consumed, actions = CASES[tc][7:]
    m = r["memory"]
    return (r["status"] == "ok" and m.get("valid") == valid and abs(m.get("avgHr",0)-avg) < .001 and abs(m.get("map",0)-mp) < .001
            and m.get("level") == level and r["consumed"] == consumed and r["actions"] == actions)
def table(c, title=""):
    out = [title, f"{'TC':<7}{'expected level/samples/actions':<40}{'actual level/samples/actions':<40}{'shock':<7}{'instr':<6}result"]
    passed = 0
    for tc in CASES:
        r = run_case(c, tc); m = r["memory"]; e = CASES[tc]
        sbp = m["sbp"]; shock = "-" if sbp == 0 else f"{m[('hr', 4*((m['head']+7)%8))]/sbp:.3f}"
        ok = verdict(r, tc); passed += ok
        act = f"{m.get('level')}/{r['consumed']}/{';'.join(r['actions']) or 'none'}" if r["status"]=="ok" else r["status"]
        out.append(f"{tc:<7}{f'{e[10]}/{e[11]}/' + (';'.join(e[12]) or 'none'):<40}{act:<40}{shock:<7}{r['count']:<6}{'PASS' if ok else 'FAIL'}")
    out.append(f"{passed}/{len(CASES)} passed")
    return "\n".join(out)
