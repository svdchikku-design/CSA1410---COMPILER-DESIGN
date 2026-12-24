#!/usr/bin/env python3
"""Each case: (input, should it be accepted?)"""
import subprocess
g = lambda lat="13.0",lon="80.0",alt="50": f"GOTO {lat} {lon} ALT {alt} ;"
cases = [("keywords","MISSION IF AND OR THEN GOTO ALT LOG LAND RETURN",True),
 ("sample",'MISSION a IF battery >= 40 THEN LAND ;',True),("comments","# x\n// y\n",True),
 ("time 00:00","time <= 00:00",True),("time 23:59","time <= 23:59",True),
 ("time 24:00","time <= 24:00",False),("time 12:60","time <= 12:60",False),("time 25:61","time <= 25:61",False),
 ("lat/lon 0.0",g("0.0","0.0"),True),("lat 90.0",g(lat="90.0"),True),("lat -90.0",g(lat="-90.0"),True),
 ("lon 180.0",g(lon="180.0"),True),("lon -180.0",g(lon="-180.0"),True),
 ("lat 90.1",g(lat="90.1"),False),("lon -180.1",g(lon="-180.1"),False),
 ("alt 0",g(alt="0"),True),("alt 120",g(alt="120"),True),("alt 121",g(alt="121"),False),
 ("121 outside ALT","battery >= 121",True),("open string",'LOG "Battery low ;',False),
 ("illegal $","battery >= 40 $ wind < 25",False),("13.08.27","13.08.27",False),("12abc","12abc",False)]
ok = 0
print(f"{'case':<18}{'expected':<10}{'got':<10}result")
for name,text,exp in cases:
    open("case.ds","w").write(text+"\n")
    got = subprocess.run(["./scanner","-q","case.ds"],capture_output=True).returncode == 0
    ok += got == exp
    w = lambda v: "accept" if v else "reject"
    print(f"{name:<18}{w(exp):<10}{w(got):<10}{'PASS' if got==exp else 'FAIL'}")
print(f"\n{ok}/{len(cases)} passed")
