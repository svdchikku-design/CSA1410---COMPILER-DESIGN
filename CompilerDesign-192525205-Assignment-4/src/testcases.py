"""Runtime cases TC-01..TC-12 and compile-time cases TC-E1..TC-E6.
Expected values for TC-07..TC-12 were derived by hand before the first interpreter run."""
from pathlib import Path
REFERENCE = (Path(__file__).parent / "reference.vs").read_text()
N2 = "notify(1,2)"; N1 = "notify(1,1)"; P2 = "page(107,2)"; P3 = "page(107,3)"
# id: hr, head, sbp, dbp, temp, age, fifo, then expected valid, avgHr, map, level, consumed, actions
CASES = {
 "TC-01": ([78]*8,0,120,80,36.8,45,[97,97],        8,78.0,93.333,0,2,[]),
 "TC-02": ([95]*8,0,100,70,37.0,50,[96,96],        8,95.0,80.0,2,2,[N2,P2]),
 "TC-03": ([88]*8,0,0,0,37.0,60,[95,95],           8,88.0,0.0,3,2,[P3]),
 "TC-04": ([80,82,-1,85,84,83,86,90],0,110,75,37.2,40,[88,99], 2,81.0,86.667,1,1,[N1]),
 "TC-05": ([130,130,131,131,131,131,131,131],0,150,90,37.0,35,[95,95], 8,130.75,110.0,3,2,[P3]),
 "TC-06": ([120]*8,0,80,40,39.0,10,[93,91],        8,120.0,53.333,3,2,[P3]),
 "TC-07": ([70,72,-1,140,142,138,141,139],3,118,78,37.1,52,[94,94], 7,120.286,91.333,0,2,[]),
 "TC-08": ([-1]+[90]*7,0,120,80,37.0,30,[96,96],   0,0.0,93.333,0,2,[]),
 "TC-09": ([85]*8,0,125,82,38.6,66,[90.0,91.0],    8,85.0,96.333,1,2,[N1]),
 "TC-10": ([85]*8,0,125,82,40.0,66,[89.9,80.0],    8,85.0,96.333,1,1,[N1]),
 "TC-11": ([90]*8,0,100,70,37.0,44,[97,97],        8,90.0,80.0,0,2,[]),
 "TC-12": ([100]*8,0,92,50,37.0,18,[96,96],        8,100.0,64.0,3,2,[P3]),
}
def state(tc):
    hr, head, sbp, dbp, temp, age = CASES[tc][:6]
    s = {("hr", 4*i): v for i, v in enumerate(hr)}
    s.update({"head":head, "sbp":sbp, "dbp":dbp, "temp":temp, ("p",0):1, ("p",4):age, ("p",16):7})
    return s, CASES[tc][6]
def lines(): return REFERENCE.split("\n")
def modified(number, new):
    l = lines(); l[number-1] = new; return "\n".join(l)
def error_cases():
    l = lines()
    e2 = list(l); e2.insert(35, "  case 2: break;")
    e3 = list(l); e3[20] = "  if (hr[(head + i) % 8] < 0) ;"; e3[24] = "}  break;"
    return {
     "TC-E1": (modified(22, l[21].replace("sum = sum +", "sum = sums +")), "undeclared identifier"),
     "TC-E2": ("\n".join(e2), "duplicate case label"),
     "TC-E3": ("\n".join(e3), "break outside loop / switch"),
     "TC-E4": (modified(36, "  case 3: page(oncall(p.bed)); break;"), "wrong number of arguments"),
     "TC-E5": (modified(31, l[30].replace("p.age", "p.height")), "no field 'height'"),
     "TC-E6": (modified(19, "level = 2.5; sum = 0; valid = 0; i = 0;"), "float assigned to int"),
    }
