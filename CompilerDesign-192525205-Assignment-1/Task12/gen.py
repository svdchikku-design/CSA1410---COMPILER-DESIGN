#!/usr/bin/env python3
"""Generate reproducible mission files: gen.py N out.ds [--errors] [--feed]"""
import sys, random
n, out = int(sys.argv[1]), sys.argv[2]
errors, feed = "--errors" in sys.argv, "--feed" in sys.argv
r = random.Random(2026)
bad = ['time <= 25:61', 'LOG "Battery low ;', 'battery >= 40 $ wind < 25']
with open(out, "w") as f:
    for i in range(n):
        f.write('MISSION run_%d IF battery >= %d AND wind < %d AND time <= %02d:%02d THEN GOTO %.4f %.4f ALT %d LOG "Deliver medicine" ;\n'
                % (i, r.randint(20,90), r.randint(10,40), r.randint(0,23), r.randint(0,59),
                   r.uniform(8,13.5), r.uniform(76.5,80.3), r.randint(0,120)))
        if feed:
            f.write('NFZ-TN-%04d %016X 2026-%02d-%02dT%02d:%02d:%02dZ ;\n'
                    % (r.randint(0,9999), r.getrandbits(64), r.randint(1,12), r.randint(1,28),
                       r.randint(0,23), r.randint(0,59), r.randint(0,59)))
        if errors and i % 100 == 99:
            f.write(bad[(i//100) % 3] + "\n")
