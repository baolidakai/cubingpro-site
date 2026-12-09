"""Part 2 Stage 1: witness-choice fix for Bowen's blocked turns.

For every non-memo turn of Bowen's scheme, enumerate ALL witnesses whose
form identity holds at the STEP START (match pairs and eye), and mark
which are partner-invariant (partner coeffs equal on the pair / zero on
the eye dial). A turn is simultaneous-clean iff it has an invariant
step-start witness.
"""
import sys, itertools
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from noflip_lib import *
from simul_diag import BOWEN_SPEC, BOWEN_WHEELS_PROSE


def all_stepstart_witnesses(Tf, S, i):
    """All (kind, ...) witnesses for turn i with forms at its step start,
    each tagged invariant=True/False w.r.t. the step partner."""
    start = (i // 2) * 2
    p = i + 1 if i % 2 == 0 else i - 1
    w = make_current_forms(Tf, S, start)
    out = []
    for a in FRONT:
        for c in (1, MOD - 1):
            if all(S[i][t] == (-c * w[a][t]) % MOD for t in range(14)):
                out.append(('eye', a, 1 if c == 1 else -1,
                            Tf[a][p] % MOD == 0))
                break
    for a, b in itertools.combinations(FRONT, 2):
        for u in (1, MOD - 1):
            if all(S[i][t] == (-u * (w[a][t] - w[b][t])) % MOD
                   for t in range(14)):
                inv = (Tf[a][p] - Tf[b][p]) % MOD == 0
                out.append(('match', a, b, 1 if u == 1 else -1, inv))
                break
    return out


def fmt_wit(w):
    if w[0] == 'eye':
        return f"eye {w[1]}->12 (c={w[2]:+d}) invariant={w[3]}"
    return f"match {w[1]}={w[2]} (u={w[3]:+d}) invariant={w[4]}"


if __name__ == "__main__":
    Tf, T, S = steps_T_S(BOWEN_STEPS)
    for i in range(14):
        if BOWEN_SPEC[i][0] == 'memo':
            print(f"x{i+1}: MEMO {BOWEN_SPEC[i][1]}")
            continue
        wits = all_stepstart_witnesses(Tf, S, i)
        clean = [w for w in wits if w[-1]]
        print(f"x{i+1} (step {i//2+1}, wheel {BOWEN_WHEELS_PROSE[i]}): "
              f"{len(wits)} step-start witnesses, {len(clean)} invariant")
        for w in wits:
            print(f"    {fmt_wit(w)}")
