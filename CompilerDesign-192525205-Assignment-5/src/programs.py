from tac import parse
SEARCH = """i = 0
found = -1
if i >= n goto (11)
t1 = 4 * i
t2 = a[t1]
if t2 == key goto (9)
i = i + 1
goto (3)
found = i
goto (12)
miss = miss + 1
pos = found + 1"""
BLOCK = "t1 = a + b\nt2 = c * d\nt3 = e - f\nt4 = t2 + t3\nr = t4 * t1"
REORDER = "t2 = c * d\nt3 = e - f\nt4 = t2 + t3\nt1 = a + b\nr = t4 * t1"
INPUT = dict(a=[5,9,7,3,8], n=5, miss=0)
NUM = dict(a=7, b=3, c=4, d=5, e=20, f=6)
