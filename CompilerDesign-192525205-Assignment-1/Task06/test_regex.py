#!/usr/bin/env python3
"""Exhaustive check of the TIME and ALTITUDE regular definitions."""
import re
TIME = re.compile(r"([01][0-9]|2[0-3]):[0-5][0-9]")
ALT  = re.compile(r"[0-9]|[1-9][0-9]|1[01][0-9]|120")
acc = [f"{h:02d}:{m:02d}" for h in range(100) for m in range(100) if TIME.fullmatch(f"{h:02d}:{m:02d}")]
assert len(acc)==1440 and acc[0]=="00:00" and acc[-1]=="23:59"
alts = [n for n in range(1000) if ALT.fullmatch(str(n))]
assert alts == list(range(121))
print(f"TIME: 10000 strings tried, {len(acc)} accepted, from {acc[0]} to {acc[-1]}")
print(f"ALTITUDE: 0..999 tried, {len(alts)} accepted, from {alts[0]} to {alts[-1]}")
