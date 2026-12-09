"""Evaluator for a pin-order method + neighbor search.

Method = (flip_pos p, steps): p = #steps before the x2 flip (p=7: no flip);
steps = list of 7 (mask, w1, w2), mask = 4 bits (TL,TR,BL,BR) in the step's
frame, w1/w2 = wheels in the step's frame (corners; normally the top pair).

Op patterns (effective dial changes, analyze letters) via the verified rule:
- pre-flip step:  pattern = rule(mask, wheel)
- post-flip step: pattern = -rule(mask, flip_wheel(wheel)),
  flip_wheel: TL->BL, TR->BR, BL->TL, BR->TR (x2 swaps top<->bottom).
  (Verified: reproduces all 8 post-flip 7sf ops with the CSV mask as-is.)

Evaluation of a method (all over Z_12):
- T (14x14 over COORDS), invertible iff det coprime to 12; S = -T^-1.
- Alignable move i (step s, viewed face F): exists a pair (d1,d2) of dials on F
  with Tfull[d1][j] == Tfull[d2][j] for every move j in step >= s, j != i
  (same-step partner and all later moves preserve the pair difference) and
  Tfull[d1][i] - Tfull[d2][i] a unit (ideally +-1). Then x_i is read off the
  dials at execution: no memory.
- Readable move i: the memo row S[i] can be written as a signed sum of <=3
  dials all on the viewed face F (using dial coord rows). Then x_i is computed
  on the spot from visible dials: no memory. (The row's value is invariant
  under earlier moves, since S.T = -I.)
- Load: R' = moves neither alignable nor readable. load = min over hold
  choices h (a step-1 move in R' whose letter formula has <=3 terms) of
  min_generators(rows of R' \\ {h}); also consider no hold. min_generators
  via mod-3 / mod-2 ranks (CRT + Nakayama).
"""
import sys, itertools, math, random
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from op_rule import op_pattern, CORNERS

FLIP_WHEEL = {"TL": "BL", "TR": "BR", "BL": "TL", "BR": "TR"}
FRONT_LETTERS = ["UL", "U", "UR", "L", "C", "R", "DL", "D", "DR"]
BACK_LETTERS = ["ul", "u", "ur", "l", "c", "r", "dl", "d", "dr"]
UNITS = {1, 5, 7, 11}


def method_patterns(p, steps):
    """Return list of 14 (plus-set, minus-set) op patterns (analyze letters)."""
    pats = []
    for s, (mask, w1, w2) in enumerate(steps):
        for w in (w1, w2):
            if s < p:  # pre-flip
                pats.append(op_pattern(mask, w))
            else:      # post-flip
                pp, mm = op_pattern(mask, FLIP_WHEEL[w])
                pats.append((mm, pp))  # negate: swap + and -
    return pats


def patterns_to_Tfull(pats):
    Tf = {L: [0] * 14 for L in LETTERS}
    for i, (plus, minus) in enumerate(pats):
        for L in plus:
            Tf[L][i] = 1
        for L in minus:
            Tf[L][i] = MOD - 1
    return Tf


def fmt_row_letters(row):
    """Express a coord row as a signed sum of dial letters if it has a sparse
    representation with coeffs +-1 over the 18 letters (uses back-corner deps)."""
    # try all signed subsets of size <= 7 over letters, via the coord rows
    # (greedy: the row's support in coords is a first guess)
    return None


def row_letter_terms(row):
    """Min #dial letters for a coord row, as a signed (+-1) sum.

    Each dial letter's coord row is a single unit vector (front/back coords
    are dials themselves; back corners are negated front corners: ul=-DL,
    ur=-DR, dl=-UL, dr=-UR). So a row needs exactly #nonzero coords letters
    if all its coefficients are +-1, else it has no +-1 letter form.
    """
    nz = [v for v in row if v != 0]
    if all(v in (1, MOD - 1) for v in nz):
        return None, len(nz)
    return None, 99


def evaluate(p, steps, label=""):
    pats = method_patterns(p, steps)
    Tf = patterns_to_Tfull(pats)
    T = [[Tf[c][j] for j in range(14)] for c in COORDS]
    det = det_int(T)
    res = {"label": label, "p": p, "steps": steps, "det": det,
           "invertible": math.gcd(det, 12) == 1}
    if not res["invertible"]:
        return res
    S = [[(-v) % MOD for v in row] for row in inv_mod(T)]
    res["S"] = S
    res["Tfull"] = Tf
    res["T"] = T
    # step index of each move, viewed face per step
    step_of = [i // 2 for i in range(14)]
    face_of_step = [FRONT_LETTERS if s < p else BACK_LETTERS for s in range(7)]
    # --- alignable ---
    # CORRECTED 2026-11-13: a move is alignable iff some pair on the viewed
    # face is preserved by all moves STRICTLY LATER in execution order (j>i)
    # and changed by +-1 by this move. The old version also required the
    # partner move (same step) to preserve the pair, but for the SECOND move
    # of a step the partner already happened, so it need not preserve
    # anything. Derivation: D_i = [-sum_{j>=i} Delta_j S[j]] . s, so only
    # Delta_j = 0 for j>i is needed (S rows independent). This was caught by
    # the user: 7sf x10 aligns ur to dl AFTER x9 is done, so 7sf is load 5.
    alignable = {}
    for i in range(14):
        s = step_of[i]
        face = face_of_step[s]
        found = None
        for d1, d2 in itertools.combinations(face, 2):
            # all strictly later moves preserve the difference
            if all(Tf[d1][j] == Tf[d2][j] for j in range(i + 1, 14)):
                diff = (Tf[d1][i] - Tf[d2][i]) % MOD
                if diff in UNITS:
                    found = (d1, d2, diff if diff <= 6 else diff - 12)
                    if abs(found[2]) == 1:
                        break
        if found:
            alignable[i] = found
    res["alignable"] = alignable
    # --- readable (fast support check) ---
    # Each dial letter is a single unit coord vector (front/back coords are
    # dials; back corners are negated front corners). So a memo row is
    # readable on the viewed face iff it has <=3 nonzero coords, all lying
    # on that face's dials, with +-1 coefficients.
    #   front face dials = front coords (indices 0..8)
    #   back face dials  = back coords (9..13) + front corners (0,2,6,8)
    readable = {}
    for i in range(14):
        if i in alignable:
            continue
        s = step_of[i]
        row = S[i]
        nz = [(t, v) for t, v in enumerate(row) if v != 0]
        if len(nz) > 3 or not all(v in (1, MOD - 1) for _, v in nz):
            continue
        idxs = {t for t, _ in nz}
        if s < p:
            if idxs <= set(range(9)):
                readable[i] = [COORDS[t] for t, _ in nz]
        else:
            if idxs <= ({0, 2, 6, 8} | set(range(9, 14))):
                readable[i] = [COORDS[t] for t, _ in nz]
    res["readable"] = readable
    # --- load ---
    R = [i for i in range(14) if i not in alignable and i not in readable]
    res["R"] = R
    rows_R = [S[i] for i in R]
    base = min_generators(rows_R)
    # hold candidates: step-1 moves in R whose letter formula is short (<=3 terms)
    load = base
    hold_used = None
    for h in R:
        if step_of[h] != 0:
            continue
        terms, n = row_letter_terms(S[h])
        if n <= 3:
            mg = min_generators([S[i] for i in R if i != h])
            if mg < load:
                load, hold_used = mg, h
    res["load"] = load
    res["hold"] = hold_used
    res["mingens_R"] = base
    res["sparsity"] = [sum(1 for v in r if v) for r in S]
    res["total_nonzero"] = sum(res["sparsity"])
    return res


def eye_check(p, steps):
    """Per-move 'solved by eye' check, EXACT linear algebra (no sampling).

    Process step by step (moves of a step read the PRE-step state, since the
    two wheels of a step turn simultaneously). State coords before step s:
        B_s = I + T[:, :2s] . S[:2s, :]   (14x14, over Z_12)
    so dial L's value before step s is the linear form w_L = DIAL_ROW[L] . B_s.
    Move i (step s) is eye-solvable if, for V = viewed-face dials in op i's
    pattern: (1) all Tf[L][i], L in V, equal one c in {+1,-1};
    (2) all w_L, L in V, are the same form w; (3) S[i] == -c*w (mod 12).
    Then the solver reads one dial (value v) and turns x_i = -c*v: no memory.
    Returns dict move -> (value-dial, coeff).
    """
    ev = evaluate(p, steps)
    if not ev["invertible"]:
        return {}
    S, Tf, T = ev["S"], ev["Tfull"], ev["T"]
    step_of = [i // 2 for i in range(14)]
    face_of_step = [FRONT_LETTERS if s < p else BACK_LETTERS for s in range(7)]
    eye = {}
    for s in range(7):
        # B_s = I + T[:, :2s] . S[:2s, :]
        Bs = [[1 if r == c else 0 for c in range(14)] for r in range(14)]
        if s > 0:
            Tpre = [[T[r][j] for j in range(2 * s)] for r in range(14)]
            Spre = [S[j] for j in range(2 * s)]
            prod = mat_mat_mod(Tpre, Spre)
            Bs = [[(Bs[r][c] + prod[r][c]) % MOD for c in range(14)]
                  for r in range(14)]
        for i in (2 * s, 2 * s + 1):
            face = face_of_step[s]
            V = [L for L in face if Tf[L][i] != 0]
            if not V:
                continue
            coeffs = {Tf[L][i] for L in V}
            if len(coeffs) != 1 or coeffs.pop() not in (1, MOD - 1):
                continue
            c = Tf[V[0]][i]
            c = 1 if c == 1 else -1
            forms = []
            for L in V:
                w = [sum(DIAL_ROW[L][k] * Bs[k][t] for k in range(14)) % MOD
                     for t in range(14)]
                forms.append(w)
            if not all(f == forms[0] for f in forms):
                continue
            w = forms[0]
            if all(S[i][t] == (-c * w[t]) % MOD for t in range(14)):
                eye[i] = (V[0], c)
    return eye


def evaluate2(p, steps, label=""):
    """evaluate() + eye (AUF) category folded into the load."""
    ev = evaluate(p, steps, label)
    if not ev["invertible"]:
        return ev
    eye = eye_check(p, steps)
    ev["eye"] = eye
    R = [i for i in range(14)
         if i not in ev["alignable"] and i not in ev["readable"] and i not in eye]
    ev["R"] = R
    rows_R = [ev["S"][i] for i in R]
    base = min_generators(rows_R)
    load = base
    hold_used = None
    step_of = [i // 2 for i in range(14)]
    for h in R:
        if step_of[h] != 0:
            continue
        terms, nterms = row_letter_terms(ev["S"][h])
        if nterms <= 3:
            mg = min_generators([ev["S"][i] for i in R if i != h])
            if mg < load:
                load, hold_used = mg, h
    ev["load"] = load
    ev["hold"] = hold_used
    ev["mingens_R"] = base
    return ev


def simulate(p, steps, n=200, seed=11):
    """End-to-end check: random scrambles, x = S.s, apply op patterns, solved?"""
    ev = evaluate(p, steps)
    if not ev["invertible"]:
        return 0, n, "not invertible"
    pats = method_patterns(p, steps)
    Tf = patterns_to_Tfull(pats)
    rnd = random.Random(seed)
    bad = 0
    for _ in range(n):
        scr = [rnd.randrange(12) for _ in range(14)]
        s = coords_of(scramble_state(scr))
        x = mat_vec_mod([ [(-v) % MOD for v in row] for row in inv_mod(ev["T"])], s)
        d = dials(scramble_state(scr))
        for L in LETTERS:
            d[L] = (d[L] + sum(Tf[L][i] * x[i] for i in range(14))) % MOD
        if any(v != 0 for v in d.values()):
            bad += 1
    return n - bad, n, "ok"


# known methods (for baseline validation)
TOMMY_STEPS = [
    ((0, 0, 1, 0), "BL", "TR"), ((1, 0, 1, 0), "TL", "TR"),
    ((1, 1, 1, 0), "TL", "BR"), ((0, 1, 1, 0), "TL", "TR"),
    ((0, 1, 1, 1), "TL", "TR"), ((0, 1, 0, 1), "TL", "TR"),
    ((0, 1, 0, 0), "TL", "TR"),
]
SF7_STEPS = [
    ((0, 1, 0, 0), "TL", "TR"), ((0, 1, 0, 1), "TL", "TR"),
    ((0, 1, 1, 1), "TL", "TR"), ((1, 1, 1, 0), "TL", "TR"),
    ((1, 0, 1, 0), "TL", "TR"), ((0, 0, 1, 0), "TL", "TR"),
    ((0, 1, 1, 0), "TL", "TR"),
]


def steps_from_tuples(t):
    return [(m, w1, w2) for (m, w1, w2) in t]


if __name__ == "__main__":
    for label, p, st in [("Tommy (no flip)", 7, steps_from_tuples(TOMMY_STEPS)),
                         ("7sf (flip after step 3)", 3, steps_from_tuples(SF7_STEPS))]:
        ev = evaluate2(p, st, label)
        print(f"=== {label} ===")
        print(f"  det={ev['det']} invertible={ev['invertible']}")
        print(f"  alignable (0-based): {sorted(ev['alignable'])}")
        for i, pr in sorted(ev['alignable'].items()):
            print(f"    x{i+1:2d}: pair {pr[0]}-{pr[1]} coeff {pr[2]}")
        print(f"  readable (0-based): { {i: v for i, v in sorted(ev['readable'].items())} }")
        print(f"  eye/AUF (0-based): { {i+1: v for i, v in sorted(ev['eye'].items())} }")
        print(f"  R (must-know moves): {[i+1 for i in ev['R']]}")
        print(f"  mingens(R)={ev['mingens_R']} hold={None if ev['hold'] is None else ev['hold']+1} load={ev['load']}")
        print(f"  S sparsity: {ev['sparsity']} total={ev['total_nonzero']}")
        ok, n, msg = simulate(p, st)
        print(f"  simulation: {ok}/{n} random scrambles solved ({msg})")
