"""The (mask, wheel) -> op-pattern rule, reverse-engineered from the 28 known ops.

Corners: TL, TR, BL, BR. Mask bits (TL,TR,BL,BR), 1 = pin up (front).
P = vertical flip: TL<->BL, TR<->BR (back-face blocks are vertically mirrored).

Rule (in the frame where the step happens; 'front' = viewed face):
  UP = corners with bit 1; DOWN = corners with bit 0.
  If mask[wheel] == 1 (own pin up):
      +set (front) = {front corner dial of C : C in UP}
      -set (back)  = union of back 2x2 blocks of C in P(UP)
  If mask[wheel] == 0 (own pin down):
      +set (front) = union of front 2x2 blocks of C in DOWN
      -set (back)  = {back corner dial of C : C in P(DOWN)}
"""
import sys
sys.path.insert(0, '.')
from clock_model import *
from matrix import *

CORNERS = ["TL", "TR", "BL", "BR"]
P = {"TL": "BL", "BL": "TL", "TR": "BR", "BR": "TR"}
FRONT_CORNER = {"TL": "UL", "TR": "UR", "BL": "DL", "BR": "DR"}
BACK_CORNER = {"TL": "ul", "TR": "ur", "BL": "dl", "BR": "dr"}
FRONT_BLOCK = {
    "TL": {"UL", "U", "L", "C"},
    "TR": {"U", "UR", "R", "C"},
    "BL": {"L", "C", "DL", "D"},
    "BR": {"C", "R", "D", "DR"},
}
BACK_BLOCK = {
    "TL": {"ul", "u", "l", "c"},
    "TR": {"u", "ur", "r", "c"},
    "BL": {"l", "c", "dl", "d"},
    "BR": {"c", "r", "d", "dr"},
}


def op_pattern(mask, wheel):
    """mask: 4-tuple bits (TL,TR,BL,BR); wheel: corner. Returns (plus, minus)
    sets of analyze-frame letters (front = uppercase, back = lowercase)."""
    bits = dict(zip(CORNERS, mask))
    UP = {c for c in CORNERS if bits[c] == 1}
    DOWN = {c for c in CORNERS if bits[c] == 0}
    if bits[wheel] == 1:
        plus = {FRONT_CORNER[c] for c in UP}
        minus = set().union(*[BACK_BLOCK[P[c]] for c in UP]) if UP else set()
    else:
        plus = set().union(*[FRONT_BLOCK[c] for c in DOWN]) if DOWN else set()
        minus = {BACK_CORNER[P[c]] for c in DOWN}
    return plus, minus


def main():
    tabs = get_method_tables()
    # pre-flip ops only: Tommy 1..14, 7sf 1..6. (mask, wheel) from tabulate.py.
    TOMMY = [
        ((0, 0, 1, 0), ("BL", "TR")), ((1, 0, 1, 0), ("TL", "TR")),
        ((1, 1, 1, 0), ("TL", "BR")), ((0, 1, 1, 0), ("TL", "TR")),
        ((0, 1, 1, 1), ("TL", "TR")), ((0, 1, 0, 1), ("TL", "TR")),
        ((0, 1, 0, 0), ("TL", "TR")),
    ]
    SF7_PRE = [
        ((0, 1, 0, 0), ("TL", "TR")), ((0, 1, 0, 1), ("TL", "TR")),
        ((0, 1, 1, 1), ("TL", "TR")),
    ]
    n_ok = n_tot = 0
    for name, steps in [("tommy", TOMMY), ("7sf", SF7_PRE)]:
        Tf = tabs[name]["Tfull"]
        for s, (mask, wheels) in enumerate(steps):
            for k in range(2):
                i = 2 * s + k
                plus, minus = op_pattern(mask, wheels[k])
                ap = {L for L in LETTERS if Tf[L][i] == 1}
                am = {L for L in LETTERS if Tf[L][i] == MOD - 1}
                ok = (plus == ap and minus == am)
                n_tot += 1
                n_ok += ok
                print(f"  {name} op{i+1:2d} mask={''.join(map(str,mask))} wheel={wheels[k]}: "
                      f"{'OK' if ok else 'MISMATCH rule+=' + str(sorted(plus)) + ' -=' + str(sorted(minus)) + ' actual+=' + str(sorted(ap)) + ' -=' + str(sorted(am))}")
    print(f"\nRule verified on {n_ok}/{n_tot} pre-flip ops")
    # enumerate all 64 (mask, wheel) patterns
    allpats = {}
    for mask in __import__("itertools").product([0, 1], repeat=4):
        for w in CORNERS:
            allpats[(mask, w)] = op_pattern(mask, w)
    distinct = {}
    for k, v in allpats.items():
        distinct.setdefault((frozenset(v[0]), frozenset(v[1])), []).append(k)
    print(f"All 64 (mask,wheel) combos -> {len(distinct)} distinct op patterns")
    return allpats, distinct


if __name__ == "__main__":
    main()
