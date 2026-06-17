#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."
python3 - <<'PY'
from sheet import Sheet

def approx(a, b, t=1e-9): return abs(a - b) < t
def chk(actual, exp, label):
    assert approx(actual, exp), f"{label}: got {actual!r}, expected {exp!r}"
def err(fn, label):
    try:
        fn()
    except Exception:
        return
    raise SystemExit(f"{label}: expected an exception, none raised")

s = Sheet()
# literals + unset = 0
s.set("A1", 5); s.set("A2", 3)
chk(s.get("A1"), 5, "literal"); chk(s.get("Z9"), 0, "unset=0")
# precedence + parens
s.set("B1", "=A1+A2*2"); chk(s.get("B1"), 11, "precedence")
s.set("B2", "=(A1+A2)*2"); chk(s.get("B2"), 16, "parens")
# ref chains + recalc on change
s.set("C1", "=B1+1"); chk(s.get("C1"), 12, "ref chain")
s.set("A1", 10)
chk(s.get("B1"), 16, "recalc B1"); chk(s.get("C1"), 17, "recalc C1")
# ranges + aggregate functions
s.set("A1", 1); s.set("A2", 2); s.set("A3", 3)
s.set("D1", "=SUM(A1:A3)"); chk(s.get("D1"), 6, "SUM")
s.set("D2", "=AVG(A1:A3)"); chk(s.get("D2"), 2, "AVG")
s.set("D3", "=MIN(A1:A3)"); chk(s.get("D3"), 1, "MIN")
s.set("D4", "=MAX(A1:A3)"); chk(s.get("D4"), 3, "MAX")
s.set("D5", "=SUM(A1:A3)*2+1"); chk(s.get("D5"), 13, "SUM in expr")
# unary minus, floats, true division
s.set("E1", "=-A2"); chk(s.get("E1"), -2, "unary")
s.set("E2", "=7/2"); chk(s.get("E2"), 3.5, "division")
s.set("E3", "=1.5+2.5"); chk(s.get("E3"), 4.0, "float")
# circular reference raises
s.set("F1", "=F2"); s.set("F2", "=F1")
err(lambda: s.get("F1"), "circular")
# div by zero + malformed raise on get
s.set("G1", "=1/0"); err(lambda: s.get("G1"), "divzero")
s.set("G2", "=A1+");  err(lambda: s.get("G2"), "malformed")
print("CI OK")
PY
