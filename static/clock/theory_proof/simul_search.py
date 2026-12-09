"""Part 2 Stages 2+: search for a fully simultaneous 5-memo no-flip scheme.

evaluate(steps):
  - T invertible (via steps_T_S)
  - per turn: invariant step-start witnesses (match/eye) -> 'clean' turns
  - non-clean turns are the memo turns; require exactly 5 and
    min_generators(their S rows) == 5
  - memo weight = total nonzero coeffs of the 5 S rows (coords);
    all_pm1 = every coeff in {+1,-1}
  - mechanical verification: greedy SIMULTANEOUS execution (memo amounts
    from S rows on initial coords; clean amounts from a chosen invariant
    witness read at the step start) == algebraic amounts, final solved,
    500 x 2 seeds.
"""
import sys, itertools, random, time
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from noflip_lib import *
from simul_fix1 import all_stepstart_witnesses

LEFT = ['TL', 'BL']
RIGHT = ['TR', 'BR']
WHEEL_PAIRS = [(a, b) for a in LEFT + RIGHT for b in LEFT + RIGHT
               if (a in LEFT) != (b in LEFT)]


def clean_map(Tf, S):
    clean = {}
    for i in range(14):
        wits = [w for w in all_stepstart_witnesses(Tf, S, i) if w[-1]]
        if wits:
            clean[i] = wits
    return clean


def wit_amount(w, d):
    if w[0] == 'eye':
        return (-w[2] * d[w[1]]) % MOD
    return (-w[3] * (d[w[1]] - d[w[2]])) % MOD


def verify_simultaneous(Tf, S, clean, memo_set, n_per_seed=500):
    ok = 0
    for seed in (11, 97):
        rnd = random.Random(seed)
        for _ in range(n_per_seed):
            scr = [rnd.randrange(12) for _ in range(14)]
            state = scramble_state(scr)
            s0 = coords_of(state)
            x = [sum(S[i][j] * s0[j] for j in range(14)) % MOD
                 for i in range(14)]
            d = dials(state)
            good = True
            for st in range(7):
                dstart = dict(d)
                for t in (2 * st, 2 * st + 1):
                    if t in memo_set:
                        amt = sum(S[t][j] * s0[j] for j in range(14)) % MOD
                    else:
                        amt = wit_amount(clean[t][0], dstart)
                    if amt != x[t]:
                        good = False
                        break
                    for L in LETTERS:
                        d[L] = (d[L] + Tf[L][t] * amt) % MOD
                if not good:
                    break
            if good and all(v == 0 for v in d.values()):
                ok += 1
    return ok


def evaluate(steps, verify=True):
    try:
        Tf, T, S = steps_T_S(steps)
    except AssertionError:
        return None
    clean = clean_map(Tf, S)
    nonclean = [i for i in range(14) if i not in clean]
    if len(nonclean) != 5:
        return None
    rows = [S[i] for i in nonclean]
    if min_generators(rows) != 5:
        return None
    weight = sum(1 for r in rows for v in r if v % MOD != 0)
    all_pm1 = all(v % MOD in (1, MOD - 1) for r in rows for v in r
                  if v % MOD != 0)
    res = {"steps": steps, "memo_set": nonclean, "clean": clean,
           "weight": weight, "all_pm1": all_pm1, "Tf": Tf, "S": S}
    if verify:
        res["verified"] = verify_simultaneous(Tf, S, clean,
                                              set(nonclean))
    return res


def row_formula(row):
    parts = []
    for c, v in zip(COORDS, row):
        v %= MOD
        if v == 0:
            continue
        sv = signed(v)
        parts.append(f"{'+' if sv > 0 else '-'}{c}" if abs(sv) == 1
                     else f"{sv:+d}*{c}")
    return "".join(parts) if parts else "0"


def describe(res):
    steps = res["steps"]
    lines = []
    for st in range(7):
        mask, w1, w2 = steps[st]
        lines.append(f"  step {st+1}: mask {''.join(map(str, mask))} "
                     f"wheels {w1}/{w2}")
        for t in (2 * st, 2 * st + 1):
            w = [w1, w2][t % 2]
            if t in res["memo_set"]:
                lines.append(f"    x{t+1} ({w}): MEMO "
                             f"{row_formula(res['S'][t])}")
            else:
                wit = res["clean"][t][0]
                if wit[0] == 'eye':
                    lines.append(f"    x{t+1} ({w}): eye {wit[1]}->12")
                else:
                    lines.append(f"    x{t+1} ({w}): match "
                                 f"{wit[1]}={wit[2]}")
    lines.append(f"  memo turns: {[i + 1 for i in res['memo_set']]}, "
                 f"weight {res['weight']}, all_pm1 {res['all_pm1']}, "
                 f"verified {res.get('verified')}/1000")
    return "\n".join(lines)


if __name__ == "__main__":
    t0 = time.time()
    base = evaluate(BOWEN_STEPS, verify=False)
    print(f"Bowen baseline evaluate: {base} "
          f"({time.time() - t0:.2f}s per evaluate)")
    # Stage 2: vary step 5 (index 4) mask + wheel pair, rest = Bowen
    print("\n--- Stage 2: Bowen with step 5 varied ---")
    found = []
    n_eval = 0
    for mask in itertools.product((0, 1), repeat=4):
        for wp in WHEEL_PAIRS:
            steps = list(BOWEN_STEPS)
            steps[4] = (mask, wp[0], wp[1])
            if steps == list(BOWEN_STEPS):
                continue
            n_eval += 1
            r = evaluate(steps, verify=False)
            if r:
                r["verified"] = verify_simultaneous(
                    r["Tf"], r["S"], r["clean"], set(r["memo_set"]))
                if r["verified"] == 1000:
                    found.append(r)
                    print(f"FOUND mask={''.join(map(str, mask))} "
                          f"wheels={wp} memo={[i+1 for i in r['memo_set']]} "
                          f"weight={r['weight']} pm1={r['all_pm1']}")
    print(f"Stage 2: {n_eval} variants evaluated, {len(found)} fully "
          f"verified simultaneous 5-memo schemes")
    for r in found[:5]:
        print(describe(r))
