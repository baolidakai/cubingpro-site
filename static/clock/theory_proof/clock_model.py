"""Clock model: faithful Python port of cubingpro clock.js + linear-algebra model.

Sources (authoritative):
- ~/workspace/cubingpro-build/cubingpro-main/hello/static/js/clock.js
  (makeClocks / makeClocks2 operation tables, analyze() letter mapping)
- hello/tutorials/7s.csv, 7sf.csv, 7sf_improved.csv (demo scrambles + memo values)
- hello/templates/7simul_flip_tool.html (canonical 14 memo formulas for 7sf)

State: clocks[f][y][x], f=0 front, f=1 back, values mod 12.
Analyze frame (flip="x2", as used by the tool + CSVs): letters map to
physical dials as in analyze() with flip="x2".
14 independent coordinates (theory page): front 9 + back 5 non-corners.
"""

import re
from fractions import Fraction

MOD = 12

# ---------------------------------------------------------------- ports
# scramble move patterns T[0..8] = UR, DR, DL, UL, U, R, D, L, ALL
T_SCR = [
    [[0, 1, 0], [0, 2, 0], [0, 1, 1], [0, 2, 1], [1, 0, 0]],                       # UR
    [[0, 1, 1], [0, 2, 1], [0, 1, 2], [0, 2, 2], [1, 0, 2]],                       # DR
    [[0, 0, 1], [0, 1, 1], [0, 0, 2], [0, 1, 2], [1, 2, 2]],                       # DL
    [[0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [1, 2, 0]],                       # UL
    [[0, 0, 0], [0, 1, 0], [0, 2, 0], [0, 0, 1], [0, 1, 1], [0, 2, 1], [1, 0, 0], [1, 2, 0]],  # U
    [[0, 1, 0], [0, 2, 0], [0, 1, 1], [0, 2, 1], [0, 1, 2], [0, 2, 2], [1, 0, 0], [1, 0, 2]],  # R
    [[0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 0, 2], [0, 1, 2], [0, 2, 2], [1, 0, 2], [1, 2, 2]],  # D
    [[0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [0, 0, 2], [0, 1, 2], [1, 2, 0], [1, 2, 2]],  # L
    [[0, 0, 0], [0, 1, 0], [0, 2, 0], [0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 0, 2], [0, 1, 2], [0, 2, 2],
     [1, 0, 0], [1, 2, 0], [1, 0, 2], [1, 2, 2]],                                   # ALL
]

# 7sf operation table (makeClocks T_op), 14 ops; ops 6..13 are post-x2-flip.
T_OP_7SF = [
    [[0, 2, 0], [0, 0, 2], [0, 2, 2], [1, 0, 0], [1, 1, 0], [1, 0, 1], [1, 1, 1], [1, 2, 1], [1, 0, 2], [1, 1, 2], [1, 2, 2]],  # 0 ur
    [[0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [1, 2, 0]],                                                                          # 1
    [[0, 2, 0], [0, 2, 2], [1, 0, 0], [1, 1, 0], [1, 0, 1], [1, 1, 1], [1, 0, 2], [1, 1, 2]],                                      # 2 L
    [[0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [0, 0, 2], [0, 1, 2], [1, 2, 0], [1, 2, 2]],                                      # 3
    [[0, 2, 0], [1, 0, 0], [1, 1, 0], [1, 0, 1], [1, 1, 1]],                                                                          # 4 UL
    [[0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 0, 2], [0, 1, 2], [0, 2, 2], [1, 2, 0], [1, 0, 2], [1, 2, 2]],  # 5
    [[0, 0, 0], [0, 1, 0], [0, 2, 0], [0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 1, 2], [0, 2, 2], [1, 0, 0], [1, 2, 0], [1, 0, 2]],  # 6 ur (x2)
    [[0, 0, 2], [1, 1, 1], [1, 2, 1], [1, 1, 2], [1, 2, 2]],                                                                          # 7
    [[0, 1, 0], [0, 2, 0], [0, 1, 1], [0, 2, 1], [0, 1, 2], [0, 2, 2], [1, 0, 0], [1, 0, 2]],                                      # 8 L (x2)
    [[0, 0, 0], [0, 0, 2], [1, 1, 0], [1, 2, 0], [1, 1, 1], [1, 2, 1], [1, 1, 2], [1, 2, 2]],                                      # 9
    [[0, 1, 1], [0, 2, 1], [0, 1, 2], [0, 2, 2], [1, 0, 2]],                                                                          # 10 UL (x2)
    [[0, 0, 0], [0, 2, 0], [0, 0, 2], [1, 0, 0], [1, 1, 0], [1, 2, 0], [1, 0, 1], [1, 1, 1], [1, 2, 1], [1, 1, 2], [1, 2, 2]],  # 11
    [[0, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [0, 2, 1], [0, 1, 2], [0, 2, 2], [1, 2, 0], [1, 0, 2]],                          # 12 \ (x2)
    [[0, 2, 0], [0, 0, 2], [1, 0, 0], [1, 1, 0], [1, 0, 1], [1, 1, 1], [1, 2, 1], [1, 1, 2], [1, 2, 2]],                          # 13
]

# Tommy operation table (makeClocks2 T_op), 14 ops; no mid-solve flip.
T_OP_TOMMY = [
    [[0, 2, 0], [1, 0, 0], [1, 1, 0], [1, 0, 1], [1, 1, 1]],                                                                          # 0 dl bottomleft
    [[0, 0, 0], [0, 0, 1], [0, 0, 2], [0, 1, 0], [0, 1, 1], [0, 1, 2], [0, 2, 1], [0, 2, 2], [1, 0, 2], [1, 2, 0], [1, 2, 2]],  # 1 dl topright
    [[0, 0, 0], [0, 2, 0], [1, 0, 0], [1, 0, 1], [1, 1, 0], [1, 1, 1], [1, 2, 1], [1, 2, 0]],                                      # 2 R topleft
    [[0, 0, 1], [0, 0, 2], [0, 1, 1], [0, 1, 2], [0, 2, 1], [0, 2, 2], [1, 0, 2], [1, 2, 2]],                                      # 3 R topright
    [[0, 0, 0], [0, 0, 2], [0, 2, 0], [1, 0, 0], [1, 0, 1], [1, 1, 0], [1, 1, 1], [1, 1, 2], [1, 2, 0], [1, 2, 1], [1, 2, 2]],  # 4 DR topleft
    [[0, 1, 1], [0, 1, 2], [0, 2, 1], [0, 2, 2], [1, 0, 2]],                                                                          # 5 DR bottomright
    [[0, 0, 0], [0, 0, 1], [0, 1, 0], [0, 1, 1], [0, 1, 2], [0, 2, 1], [0, 2, 2], [1, 0, 2], [1, 2, 0]],                          # 6 \ topleft
    [[0, 0, 2], [0, 2, 0], [1, 0, 0], [1, 0, 1], [1, 1, 0], [1, 1, 1], [1, 1, 2], [1, 2, 1], [1, 2, 2]],                          # 7 \ topright
    [[0, 0, 0], [0, 0, 1], [0, 1, 0], [0, 1, 1], [1, 2, 0]],                                                                          # 8 UL topleft
    [[0, 0, 2], [0, 2, 0], [0, 2, 2], [1, 0, 0], [1, 0, 1], [1, 0, 2], [1, 1, 0], [1, 1, 1], [1, 1, 2], [1, 2, 1], [1, 2, 2]],  # 9 UL topright
    [[0, 0, 0], [0, 0, 1], [0, 1, 0], [0, 1, 1], [0, 2, 0], [0, 2, 1], [1, 0, 0], [1, 2, 0]],                                      # 10 L topleft
    [[0, 0, 2], [0, 2, 2], [1, 0, 1], [1, 0, 2], [1, 1, 1], [1, 1, 2], [1, 2, 1], [1, 2, 2]],                                      # 11 L topright
    [[0, 0, 0], [0, 0, 1], [0, 1, 0], [0, 1, 1], [0, 1, 2], [0, 2, 0], [0, 2, 1], [0, 2, 2], [1, 0, 0], [1, 0, 2], [1, 2, 0]],  # 12 ur topleft
    [[0, 0, 2], [1, 1, 1], [1, 1, 2], [1, 2, 1], [1, 2, 2]],                                                                          # 13 ur topright
]

# analyze() letter -> physical (f, y, x), flip = "x2"
LETTER_POS = {
    "UL": (0, 0, 0), "U": (0, 0, 1), "UR": (0, 0, 2),
    "L": (0, 1, 0), "C": (0, 1, 1), "R": (0, 1, 2),
    "DL": (0, 2, 0), "D": (0, 2, 1), "DR": (0, 2, 2),
    "ul": (1, 2, 2), "u": (1, 2, 1), "ur": (1, 2, 0),
    "l": (1, 1, 2), "c": (1, 1, 1), "r": (1, 1, 0),
    "dl": (1, 0, 2), "d": (1, 0, 1), "dr": (1, 0, 0),
}
LETTERS = list(LETTER_POS.keys())
# 14 independent coordinates: front 9 + back 5 non-corners (theory page)
COORDS = ["UL", "U", "UR", "L", "C", "R", "DL", "D", "DR",
          "u", "l", "c", "r", "d"]
BACK_CORNERS = ["ul", "ur", "dl", "dr"]


def new_clocks():
    return [[[0, 0, 0], [0, 0, 0], [0, 0, 0]],
            [[0, 0, 0], [0, 0, 0], [0, 0, 0]]]


def apply_scramble(clocks, scr):
    """scr: 14 ints. Mirrors clock.js scramble loop."""
    for i in range(14):
        for (f, x, y) in T_SCR[i if i < 9 else i - 9 + 4]:
            a = scr[i]
            if i < 9:
                f = 1 - f
                a = -a
            if f == 1:
                a = -a
            clocks[f][y][x] += a
    return clocks


def apply_ops_7sf(clocks, ops):
    """Mirrors makeClocks operations loop (7sf, x2 flip after op 5)."""
    for i in range(14):
        for (f, x, y) in T_OP_7SF[i]:
            a = ops[i]
            f = 1 - f
            if i >= 6:
                a = -a
            if f == 1:
                a = -a
            clocks[f][y][x] += a
    return clocks


def apply_ops_tommy(clocks, ops):
    """Mirrors makeClocks2 operations loop (Tommy, no mid flip)."""
    for i in range(14):
        for (f, row, col) in T_OP_TOMMY[i]:
            a = ops[i]
            if f == 1:
                a = -a
                row = 2 - row
                col = 2 - col
            clocks[f][row][col] += a
    return clocks


def mod12(clocks):
    for f in range(2):
        for y in range(3):
            for x in range(3):
                clocks[f][y][x] %= MOD
    return clocks


def dials(clocks):
    """Letter -> value (0..11), analyze/x2 frame."""
    return {L: clocks[f][y][x] % MOD for L, (f, y, x) in LETTER_POS.items()}


def coords_of(clocks):
    d = dials(clocks)
    return [d[c] for c in COORDS]


def scramble_state(scr):
    return mod12(apply_scramble(new_clocks(), scr))


# ---------------------------------------------------------------- formulas
FORMULA_RE = re.compile(r"([+-]?)(UL|UR|DL|DR|ul|ur|dl|dr|U|L|C|R|D|u|l|c|r|d)")


def parse_formula(s):
    """'D-R+ul-l' -> dict letter -> coeff (mod 12)."""
    out = {}
    for sign, letter in FORMULA_RE.findall(s.replace(" ", "")):
        out[letter] = out.get(letter, 0) + (-1 if sign == "-" else 1)
    return {k: v % MOD for k, v in out.items() if v % MOD != 0}


def eval_formula(d, s):
    f = parse_formula(s)
    return sum(coef * d[L] for L, coef in f.items()) % MOD


def signed(v):
    v %= MOD
    return v - MOD if v > 6 else v


# canonical 7sf memo formulas (tool page), x1..x14
M7SF = ["D-R+ul-l", "-u+c", "R-D", "u-l", "D-C", "R-DR+l-u",
        "d-r+UL-L", "C-U", "r-d", "U-L", "d-c", "r-dr+L-U",
        "R+L-UL-DR+c-u-d", "U+D-C-DL-UR-l-r"]
# Tommy memo formulas (7s.csv), x1..x6; x7..x14 are alignments (computed later)
M_TOMMY = ["c-d", "dr-r+U-L", "L-U", "d-r",
           "UR-U+C-D+l-ul+r", "u-c+d+UL-L+DR-R"]
