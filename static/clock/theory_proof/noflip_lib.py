"""Shared library for the no-flip low-memo research (2026-11-20).

Conventions (anchored to the site):
- Masks are 4-bit tuples in (UL, UR, DL, DR) corner order == the site CSV
  change_pins tuples == framework masks in evaluate.py / gen_bowen_js.py.
  (Physical up/down labelling of the bits is the site's business; the algebra
  only uses the bits -> op_pattern mapping, which is verified against
  clock.js.)
- Op patterns come from op_rule.op_pattern (verified 28/28 against the
  clock.js tables for Tommy + 7sf pre-flip ops).
- Letters / coords as in clock_model.py (analyze frame, flip="x2").
"""
import sys, itertools, random
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from op_rule import op_pattern
from evaluate import method_patterns, patterns_to_Tfull

FRONT = ["UL", "U", "UR", "L", "C", "R", "DL", "D", "DR"]
BACK_COORDS = ["u", "l", "c", "r", "d"]

TOMMY_STEPS = [
    ((0, 0, 1, 0), "BL", "TR"), ((1, 0, 1, 0), "TL", "TR"),
    ((1, 1, 1, 0), "TL", "BR"), ((0, 1, 1, 0), "TL", "TR"),
    ((0, 1, 1, 1), "TL", "TR"), ((0, 1, 0, 1), "TL", "TR"),
    ((0, 1, 0, 0), "TL", "TR"),
]
BOWEN_STEPS = [
    ((0, 1, 1, 1), "TL", "TR"), ((0, 0, 1, 0), "TL", "BL"),
    ((1, 0, 1, 0), "TL", "TR"), ((1, 1, 1, 0), "TR", "BR"),
    ((0, 1, 1, 0), "TR", "TL"), ((0, 1, 0, 1), "TR", "TL"),
    ((0, 1, 0, 0), "TR", "TL"),
]

# Published memo formulas -> 0-based op index. Tommy mapping from 7s.csv
# step texts: M1->op1(BL), M2->op2(TR), M4->op3(TL), M3->op4(TR),
# M5->op7(TL), M6->op8(TR). Bowen from bowens_7s.csv / bowens md.
TOMMY_MEMO = {
    0: "c-d",                    # M1
    1: "dr-r+U-L",               # M2
    3: "L-U",                    # M3
    2: "d-r",                    # M4
    6: "UR-U+C-D+l-ul+r",        # M5
    7: "u-c+d+UL-L+DR-R",        # M6
}
BOWEN_MEMO = {
    1: "R-DR+l-u",               # M1
    2: "U-UR-L-r",               # M3, letter form of (U-L)+(dr-r)
    3: "c-d",                    # M2
    4: "d-r",                    # M4
    8: "UL-L-R+DR+u-c+d",        # M5
}
DEMO_SCR = [5, 3, 3, 2, 7, 1, 5, 1, 11, 9, 2, 3, 8, 1]
TOMMY_DEMO_OPS = [-1, 3, -2, 1, 5, -3, -3, 5, 3, 1, 1, 4, -1, 2]
BOWEN_DEMO_OPS = [3, 1, 3, -1, -2, 1, 5, -3, 5, -3, 4, 1, 2, -1]


def steps_T_S(steps):
    """(Tfull, T, S) for a no-flip step list via the op_rule patterns."""
    Tf = patterns_to_Tfull(method_patterns(7, steps))
    T = [[Tf[c][j] for j in range(14)] for c in COORDS]
    Ti = inv_mod(T)
    assert Ti is not None, "T not invertible"
    S = [[(-v) % MOD for v in row] for row in Ti]
    return Tf, T, S


def current_forms(T, S, upto):
    """w[L] = coord form of dial L's value just before turn `upto`
    (state = s + T[:, :upto] . x[:upto], x[j] = S[j].s).
    Returns dict letter -> 14-vector over COORDS."""
    w = {}
    for L in LETTERS:
        row = DIAL_ROW[L][:]
        for j in range(upto):
            c = None
            # dial L's change under turn j: use Tfull coefficient
            c = TFULL_CUR[L][j]
            if c:
                for t in range(14):
                    row[t] = (row[t] + c * S[j][t]) % MOD
        w[L] = row
    return w


# current_forms needs the method's Tfull; set per call via context
TFULL_CUR = None


def make_current_forms(Tf, S, upto):
    w = {}
    for L in LETTERS:
        row = DIAL_ROW[L][:]
        for j in range(upto):
            c = Tf[L][j]
            if c:
                for t in range(14):
                    row[t] = (row[t] + c * S[j][t]) % MOD
        w[L] = row
    return w


def match_eye_maps(Tf, S, simultaneous=False):
    """Exact execution-readability maps, by form identity.

    For turn i, current-value forms w are taken just before turn i
    (sequential) or just before turn i's step (simultaneous).
    MATCH: S[i] == -u*(w_a - w_b) for front dials a != b, u in {+1,-1}
           (turn wheel i until a == b; u = Tf[a][i]-Tf[b][i]).
    EYE:   S[i] == -c*w_a for a front dial a, c in {+1,-1}
           (turn wheel i until a reads 12).
    Returns (match_map, eye_map): move -> witness.
    """
    match_map, eye_map = {}, {}
    for i in range(14):
        upto = (i // 2) * 2 if simultaneous else i
        w = make_current_forms(Tf, S, upto)
        Si = S[i]
        for a in FRONT:
            for c in (1, MOD - 1):
                if all(Si[t] == (-c * w[a][t]) % MOD for t in range(14)):
                    eye_map[i] = (a, 1 if c == 1 else -1)
                    break
            if i in eye_map:
                break
        found = False
        for a, b in itertools.combinations(FRONT, 2):
            for u in (1, MOD - 1):
                if all(Si[t] == (-u * (w[a][t] - w[b][t])) % MOD
                       for t in range(14)):
                    match_map[i] = (a, b, 1 if u == 1 else -1)
                    found = True
                    break
            if found:
                break
    return match_map, eye_map


def readable_map(Tf, S, max_terms=3, simultaneous=False):
    """READ: S[i] == sum of <=max_terms signed current front-dial forms
    (coeffs +-1). Returns move -> list of (letter, sign)."""
    out = {}
    for i in range(14):
        upto = (i // 2) * 2 if simultaneous else i
        w = make_current_forms(Tf, S, upto)
        Si = S[i]
        got = None
        for k in range(1, max_terms + 1):
            for combo in itertools.combinations(FRONT, k):
                for signs in itertools.product((1, MOD - 1), repeat=k):
                    if all(sum(sg * w[L][t] for L, sg in zip(combo, signs))
                           % MOD == Si[t] for t in range(14)):
                        got = [(L, 1 if sg == 1 else -1)
                               for L, sg in zip(combo, signs)]
                        break
                if got:
                    break
            if got:
                break
        if got:
            out[i] = got
    return out


def memo_count(S, free_set):
    """min_generators over Z_12 of the S-rows of non-free turns."""
    R = [i for i in range(14) if i not in free_set]
    rows = [S[i] for i in R]
    return {"R": [i + 1 for i in R], "n_R": len(R),
            "mingens": min_generators(rows),
            "rank2": rank_mod_prime(rows, 2) if rows else 0,
            "rank3": rank_mod_prime(rows, 3) if rows else 0}
