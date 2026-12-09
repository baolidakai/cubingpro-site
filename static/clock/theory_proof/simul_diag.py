"""Part 1: within-step simultaneity diagnosis.

For Bowen's published scheme (prose rules/wheels from
bowens_7simul_5memo.md), Tommy's, and the Nov-13 14-term scheme:

A. Exact pattern criterion: for each step, for each match/eye turn with
   reference dials (a, b) [or (a) for eye], the partner turn p creates a
   dependency iff (Tf[a][p] - Tf[b][p]) % 12 != 0 (eye: Tf[a][p] != 0).
   Memo turns are never dependent but can cause one.
B. Mechanical check over random scrambles: evolve the state with the
   algebraic amounts; at each step start, read BOTH turn amounts from
   the step-start state (memo formulas from the initial dials,
   match/eye deltas from the step-start dials) and compare with the
   algebraic amounts for that step. A mismatch flags the step.
C. Sequential published greedy amounts == algebraic (anchor re-check).
"""
import sys, random
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from noflip_lib import *

HAND = {'TL': 'left', 'BL': 'left', 'TR': 'right', 'BR': 'right'}


def match_sign(Tf, S, i, a, b):
    """u with S[i] == -u*(w_a - w_b), w = forms just before turn i."""
    w = make_current_forms(Tf, S, i)
    for u in (1, MOD - 1):
        if all(S[i][t] == (-u * (w[a][t] - w[b][t])) % MOD
               for t in range(14)):
            return 1 if u == 1 else -1
    return None


def eye_sign(Tf, S, i, a):
    w = make_current_forms(Tf, S, i)
    for c in (1, MOD - 1):
        if all(S[i][t] == (-c * w[a][t]) % MOD for t in range(14)):
            return 1 if c == 1 else -1
    return None


def build_rules(Tf, S, spec):
    """spec: turn -> ('memo', formula) | ('match', a, b) | ('eye', a).
    Returns turn -> executable rule with resolved sign."""
    rules = {}
    for i, r in spec.items():
        if r[0] == 'memo':
            rules[i] = ('memo', r[1])
        elif r[0] == 'match':
            u = match_sign(Tf, S, i, r[1], r[2])
            assert u is not None, f"x{i+1} match {r[1]}={r[2]} not an identity"
            rules[i] = ('match', r[1], r[2], u)
        else:
            c = eye_sign(Tf, S, i, r[1])
            assert c is not None, f"x{i+1} eye {r[1]} not an identity"
            rules[i] = ('eye', r[1], c)
    return rules


def rule_amount(rule, d, d0):
    if rule[0] == 'memo':
        return eval_formula(d0, rule[1])
    if rule[0] == 'match':
        _, a, b, u = rule
        return (-u * (d[a] - d[b])) % MOD
    _, a, c = rule
    return (-c * d[a]) % MOD


def diagnose(name, steps, spec, wheels, n_scr=1000):
    Tf, T, S = steps_T_S(steps)
    rules = build_rules(Tf, S, spec)
    print(f"\n================ {name} ================")
    # --- A. pattern criterion ---
    print("A. Pattern criterion (exact, per step):")
    flagged = []
    for s in range(7):
        i, p = 2 * s, 2 * s + 1
        msgs = []
        for (t, q) in ((i, p), (p, i)):
            r = rules[t]
            if r[0] == 'match':
                _, a, b, u = r
                dep = (Tf[a][q] - Tf[b][q]) % MOD != 0
                if dep:
                    msgs.append(
                        f"x{t+1} match {a}={b} BLOCKED by x{q+1}: partner "
                        f"moves {a} by {Tf[a][q]%MOD:+d} vs {b} by "
                        f"{Tf[b][q]%MOD:+d} (signed mod-12: "
                        f"{signed(Tf[a][q])}, {signed(Tf[b][q])})")
            elif r[0] == 'eye':
                _, a, c = r
                if Tf[a][q] % MOD != 0:
                    msgs.append(
                        f"x{t+1} eye {a}->12 BLOCKED by x{q+1}: partner "
                        f"moves {a} by {signed(Tf[a][q])}")
        tag = "NOT simultaneous" if msgs else "simultaneous OK"
        print(f"  step {s+1} (x{i+1} {wheels[i]}/{HAND[wheels[i]]}, "
              f"x{p+1} {wheels[p]}/{HAND[wheels[p]]}): {tag}")
        for m in msgs:
            print(f"      {m}")
        if msgs:
            flagged.append(s + 1)
    # --- B/C. mechanical over scrambles ---
    mismatch = {s: 0 for s in range(7)}
    seq_bad = 0
    for seed in (11, 97):
        rnd = random.Random(seed)
        for _ in range(n_scr // 2):
            scr = [rnd.randrange(12) for _ in range(14)]
            state = scramble_state(scr)
            s = coords_of(state)
            x = [sum(S[i][j] * s[j] for j in range(14)) % MOD
                 for i in range(14)]
            d0 = dials(state)
            d = dict(d0)
            # sequential published greedy (anchor re-check)
            dseq = dict(d0)
            for i in range(14):
                t = rule_amount(rules[i], dseq, d0)
                if t != x[i]:
                    seq_bad += 1
                for L in LETTERS:
                    dseq[L] = (dseq[L] + Tf[L][i] * t) % MOD
            # simultaneous reading at each step start, algebraic history
            for st in range(7):
                i, p = 2 * st, 2 * st + 1
                for t in (i, p):
                    amt = rule_amount(rules[t], d, d0)
                    if amt != x[t]:
                        mismatch[st] += 1
                for t in (i, p):
                    for L in LETTERS:
                        d[L] = (d[L] + Tf[L][t] * x[t]) % MOD
    print(f"B. Mechanical check ({n_scr} scrambles): step-start-read amount "
          f"mismatches per step (of {2*n_scr} turn-readings... per step of "
          f"{n_scr} scrambles):")
    for st in range(7):
        print(f"    step {st+1}: {mismatch[st]} scrambles with a wrong "
              f"step-start amount")
    print(f"C. Sequential published greedy != algebraic count: {seq_bad}")
    print(f"Flagged steps (pattern criterion): {flagged}")
    return flagged, mismatch


# ---------------- Bowen: prose rules and wheels (user frame) ----------------
BOWEN_SPEC = {
    0: ('match', 'C', 'D'),
    1: ('memo', BOWEN_MEMO[1]),
    2: ('memo', BOWEN_MEMO[2]),
    3: ('memo', BOWEN_MEMO[3]),
    4: ('memo', BOWEN_MEMO[4]),
    5: ('match', 'U', 'L'),
    6: ('match', 'UL', 'U'),
    7: ('match', 'C', 'U'),      # prose: BR aligns C to U
    8: ('memo', BOWEN_MEMO[8]),
    9: ('match', 'UL', 'DL'),
    10: ('match', 'R', 'DR'),
    11: ('match', 'UL', 'R'),
    12: ('eye', 'UR'),
    13: ('match', 'UL', 'UR'),
}
BOWEN_WHEELS_PROSE = ['TL', 'TR', 'TR', 'BL', 'TL', 'TR', 'TL', 'BR',
                      'TR', 'TL', 'TR', 'TL', 'TR', 'TL']

# Bowen variant: x8 with the anchored findings-table witness (UL, C)
BOWEN_SPEC_ALT8 = dict(BOWEN_SPEC)
BOWEN_SPEC_ALT8[7] = ('match', 'UL', 'C')

# ---------------- Tommy: witnesses from sequential match/eye maps ----------
def spec_from_maps(steps, memo):
    Tf, T, S = steps_T_S(steps)
    mm, em = match_eye_maps(Tf, S)
    spec = {}
    for i in range(14):
        if i in memo:
            spec[i] = ('memo', memo[i])
        elif i in mm:
            a, b, u = mm[i]
            spec[i] = ('match', a, b)
        elif i in em:
            spec[i] = ('eye', em[i][0])
        else:
            raise AssertionError(f"x{i+1} unexplained")
    return spec

TOMMY_WHEELS = [w for st in TOMMY_STEPS for w in st[1:]]

NOV13_STEPS = [
    ((1, 0, 1, 0), "TL", "TR"), ((0, 1, 0, 1), "TL", "TR"),
    ((0, 1, 1, 1), "TL", "TR"), ((1, 1, 1, 0), "BR", "TR"),
    ((0, 0, 1, 0), "BL", "BR"), ((0, 1, 0, 0), "BL", "TR"),
    ((0, 1, 1, 0), "BL", "BR"),
]
NOV13_MEMO = {0: "d-r", 3: "u-l", 8: "c-d", 9: "U-UR-L-r",
              10: "-R-DL+D-l"}
NOV13_WHEELS = [w for st in NOV13_STEPS for w in st[1:]]


if __name__ == "__main__":
    diagnose("Bowen published (prose witnesses)", BOWEN_STEPS,
             BOWEN_SPEC, BOWEN_WHEELS_PROSE)
    diagnose("Bowen variant (x8 witness UL=C, anchored table)", BOWEN_STEPS,
             BOWEN_SPEC_ALT8, BOWEN_WHEELS_PROSE)
    diagnose("Tommy published", TOMMY_STEPS,
             spec_from_maps(TOMMY_STEPS, TOMMY_MEMO), TOMMY_WHEELS)
    diagnose("Nov-13 14-term scheme", NOV13_STEPS,
             spec_from_maps(NOV13_STEPS, NOV13_MEMO), NOV13_WHEELS)
