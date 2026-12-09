"""Library for the min-weight simultaneous 5-memo search (2026-11-21).

- inv_mod_fast: inverse over Z_12 via CRT (Gauss-Jordan mod 3 and mod 4),
  ~10x faster than matrix.inv_mod's adjugate.
- screen(steps): fast version of simul_search.evaluate(verify=False).
- Basis machinery: for a valid skeleton, the residual module R is the
  Z_12-span of the 5 non-clean S rows. Stored values = a basis of R
  (5 generators spanning R). basis_search finds a min-total-weight
  basis (weight = #nonzero coords), via enumeration of R's short
  elements + DFS with CRT span-cardinality pruning.
- solve_coeffs / verify_basis: express each memo turn's S row in the
  basis and mechanically verify greedy simultaneous execution.
"""
import sys, itertools, time
sys.path.insert(0, '.')
import numpy as np
from clock_model import *
from matrix import *
from noflip_lib import *
from simul_search import clean_map, wit_amount

MODN = 12


# ---------------------------------------------------------------- fast inverse
def _inv_pp(A, m, unit):
    """Gauss-Jordan inverse of A over Z_m (m=3 prime, or m=4 with unit=odd).
    Returns None if not invertible."""
    n = len(A)
    M = [[A[i][j] % m for j in range(n)] +
         [1 if i == j else 0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = next((r for r in range(col, n) if unit(M[r][col] % m)), None)
        if piv is None:
            return None
        M[col], M[piv] = M[piv], M[col]
        inv = pow(M[col][col] % m, -1, m)
        M[col] = [(v * inv) % m for v in M[col]]
        for r in range(n):
            if r != col and M[r][col] % m:
                f = M[r][col] % m
                M[r] = [(a - f * b) % m for a, b in zip(M[r], M[col])]
    return [row[n:] for row in M]


def inv_mod_fast(A):
    A3 = _inv_pp(A, 3, lambda v: v % 3 != 0)
    if A3 is None:
        return None
    A4 = _inv_pp(A, 4, lambda v: v % 2 == 1)
    if A4 is None:
        return None
    n = len(A)
    return [[(4 * A3[i][j] + 9 * A4[i][j]) % MOD for j in range(n)]
            for i in range(n)]


def steps_T_S_fast(steps):
    Tf = patterns_to_Tfull(method_patterns(7, steps))
    T = [[Tf[c][j] for j in range(14)] for c in COORDS]
    Ti = inv_mod_fast(T)
    if Ti is None:
        return None
    S = [[(-v) % MOD for v in row] for row in Ti]
    return Tf, T, S


def screen(steps):
    """Fast evaluate(verify=False). Returns dict or None."""
    r = steps_T_S_fast(steps)
    if r is None:
        return None
    Tf, T, S = r
    clean = clean_map(Tf, S)
    nonclean = [i for i in range(14) if i not in clean]
    if len(nonclean) != 5:
        return None
    rows = [S[i] for i in nonclean]
    if min_generators(rows) != 5:
        return None
    weight = sum(1 for row in rows for v in row if v % MOD != 0)
    return {"steps": [tuple(s) for s in steps], "memo_set": nonclean,
            "clean": clean, "weight": weight, "Tf": Tf, "S": S}


# ---------------------------------------------------------------- R enumeration
def enumerate_module(rows):
    """All elements of span(rows) over Z_12 (rows: 5 x 14).
    Returns (elems, size): elems = dict tuple->combo (first combo found),
    size = |span|."""
    R = np.array(rows, dtype=np.int64) % 12
    k = R.shape[0]
    grids = np.indices((12,) * k, dtype=np.int64).reshape(k, -1).T
    V = (grids @ R) % 12
    elems = {}
    for c, v in zip(grids, V):
        t = tuple(int(x) for x in v)
        if t not in elems:
            elems[t] = tuple(int(x) for x in c)
    return elems, len(elems)


def span_sets(vectors):
    """(set4, set3): spans of `vectors` reduced mod 4 and mod 3, as sets
    of tuples. |span over Z_12| = |set4| * |set3| (CRT)."""
    out = []
    for m in (4, 3):
        red = [tuple(v % m for v in vec) for vec in vectors]
        cur = {tuple([0] * 14)}
        for rv in red:
            add = set()
            for c in range(m):
                cv = tuple((c * x) % m for x in rv)
                for s in cur:
                    add.add(tuple((a + b) % m for a, b in zip(s, cv)))
            cur |= add
        out.append(cur)
    return out[0], out[1]


def _unit_canonical(vec):
    best = None
    for u in (1, 5, 7, 11):
        t = tuple((u * v) % MOD for v in vec)
        if best is None or t < best:
            best = t
    return best


def module_elements(rows):
    """All 12^5 combos of the 5 rows (with duplicates), as an
    (12^5, 14) numpy array."""
    R = np.array(rows, dtype=np.int64) % 12
    grids = np.indices((12,) * 5, dtype=np.int64).reshape(5, -1).T
    return (grids @ R) % 12


def module_stats(rows):
    """(|span(rows)|, min weight of a nonzero element)."""
    U = np.unique(module_elements(rows), axis=0)
    w = (U != 0).sum(axis=1)
    nz = w[w > 0]
    return len(U), int(nz.min())


def short_candidates(rows, wmax, extra_rows=()):
    """Candidate basis elements: elements of span(rows) with weight
    <= wmax, deduped up to unit multiples, sorted by (weight, tuple).
    extra_rows (e.g. the original rows) are always included."""
    U = np.unique(module_elements(rows), axis=0)
    size = len(U)
    R4, R3 = span_sets([np.array(r, dtype=np.int64) for r in rows])
    assert len(R4) * len(R3) == size
    w = (U != 0).sum(axis=1)
    cand = {}
    for row, wt in zip(U[w <= wmax], w[w <= wmax]):
        t = tuple(int(x) for x in row)
        cand[_unit_canonical(t)] = int(wt)
    for r in extra_rows:
        t = tuple(v % MOD for v in r)
        cand[_unit_canonical(t)] = sum(1 for v in t if v)
    out = sorted(((wt, t) for t, wt in cand.items()),
                 key=lambda p: (p[0], p[1]))
    return out, size, len(R4), len(R3)


def basis_search(rows, target, wmax=9, node_cap=4_000_000, exact=False):
    """DFS for a basis of R=span(rows) with total weight < target
    (or <= target if exact=False and a basis of weight == target is
    acceptable as 'not beating'; we search strictly < target unless
    exact=True, in which case minimize with initial best = target).
    Returns (best_weight, best_basis(list of tuples), stats) or
    (None, None, stats) if no basis with weight < target exists
    (within candidate/node limits)."""
    cand, size, size4, size3 = short_candidates(
        rows, wmax, extra_rows=rows)
    weights = [w for w, _ in cand]
    n = len(cand)
    # suffix lower bounds: min extra sum picking r more from index i
    import bisect
    stats = {"candidates": n, "nodes": 0, "capped": False,
             "module_size": size}
    best = [target if not exact else target + 1]
    best_basis = [None]
    # suffix sums of the globally sorted weights (valid lower bound)
    suf = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        suf[i] = suf[i + 1] + weights[i]

    def lb(i, r):
        # min sum of r weights chosen from cand[i:]
        if i + r > n:
            return 10 ** 9
        return suf[i] - suf[i + r]

    chosen = []

    def dfs(i, cur_sum, set4, set3):
        stats["nodes"] += 1
        if stats["nodes"] > node_cap:
            stats["capped"] = True
            return
        r = 5 - len(chosen)
        if r == 0:
            if len(set4) * len(set3) == size and cur_sum < best[0]:
                best[0] = cur_sum
                best_basis[0] = list(chosen)
            return
        if cur_sum + lb(i, r) >= best[0]:
            return
        # CRT growth feasibility
        if size4 > len(set4) * (4 ** r) or size3 > len(set3) * (3 ** r):
            return
        for j in range(i, n - r + 1):
            w, t = cand[j]
            if cur_sum + w + lb(j + 1, r - 1) >= best[0]:
                break  # weights ascending: further j only worse
            if tuple(v % 4 for v in t) in set4 and \
               tuple(v % 3 for v in t) in set3:
                continue  # already in span: useless in a basis
            # extend span sets
            n4, n3 = set(set4), set(set3)
            for m, acc in ((4, n4), (3, n3)):
                rv = tuple(int(x) % m for x in t)
                add = set()
                base = list(acc)
                for c in range(1, m):
                    cv = tuple((c * x) % m for x in rv)
                    for s in base:
                        add.add(tuple((a + b) % m for a, b in zip(s, cv)))
                acc |= add
            chosen.append(t)
            dfs(j + 1, cur_sum + w, n4, n3)
            chosen.pop()
            if stats["capped"]:
                return

    zero4 = {tuple([0] * 14)}
    zero3 = {tuple([0] * 14)}
    dfs(0, 0, zero4, zero3)
    if best_basis[0] is None:
        return None, None, stats
    return best[0], best_basis[0], stats


# ---------------------------------------------------------------- coefficients
def solve_coeffs(basis, target_row):
    """Find a in Z_12^5 with sum_j a_j * basis[j] == target_row (mod 12),
    via CRT: Gaussian elimination mod 3, brute force mod 4."""
    V = np.array(basis, dtype=np.int64) % 12
    b = np.array(target_row, dtype=np.int64) % 12
    # mod 3: solve a . V = b over F_3 (5 unknowns, 14 eqs)
    A = [[int(x) for x in row] for row in (V % 3).T]  # 14 x 5
    bb = [int(x) for x in (b % 3)]
    rows = [list(A[i]) + [bb[i]] for i in range(14)]
    piv_cols = []
    r0 = 0
    for c in range(5):
        piv = next((r for r in range(r0, 14) if rows[r][c] % 3), None)
        if piv is None:
            continue
        rows[r0], rows[piv] = rows[piv], rows[r0]
        inv = pow(rows[r0][c] % 3, -1, 3)
        rows[r0] = [(v * inv) % 3 for v in rows[r0]]
        for r in range(14):
            if r != r0 and rows[r][c] % 3:
                f = rows[r][c] % 3
                rows[r] = [(x - f * y) % 3 for x, y in zip(rows[r], rows[r0])]
        piv_cols.append(c)
        r0 += 1
    a3 = [0] * 5
    for i, c in enumerate(piv_cols):
        a3[c] = rows[i][5] % 3
    assert all(sum(a3[j] * int(V[j][t]) for j in range(5)) % 3 == int(b[t]) % 3
               for t in range(14)), "mod-3 solve failed"
    # mod 4: brute force
    grids = np.indices((4,) * 5, dtype=np.int64).reshape(5, -1).T
    got = (grids @ (V % 4)) % 4
    want = (b % 4)
    hits = np.where((got == want).all(axis=1))[0]
    assert len(hits), "mod-4 solve failed"
    a4 = [int(x) for x in grids[hits[0]]]
    a = [(4 * a3[j] + 9 * a4[j]) % 12 for j in range(5)]
    assert all(sum(a[j] * int(V[j][t]) for j in range(5)) % 12 == int(b[t])
               for t in range(14)), "CRT solve failed"
    return a


def verify_basis(Tf, S, clean, memo_set, basis, coeffs, n_per_seed=500):
    """Mechanical greedy SIMULTANEOUS execution with basis memos:
    stored_j = basis[j] . s0; memo turn t amount = sum_j coeffs[t][j] *
    stored_j. Clean turns from invariant witnesses at step start.
    Returns #scrambles (of 2*n_per_seed) with all amounts == algebraic
    and final state solved."""
    ok = 0
    for seed in (11, 97):
        rnd = random.Random(seed)
        for _ in range(n_per_seed):
            scr = [rnd.randrange(12) for _ in range(14)]
            state = scramble_state(scr)
            s0 = coords_of(state)
            x = [sum(S[i][j] * s0[j] for j in range(14)) % MOD
                 for i in range(14)]
            stored = [sum(basis[j][t] * s0[t] for t in range(14)) % MOD
                      for j in range(5)]
            d = dials(state)
            good = True
            for st in range(7):
                dstart = dict(d)
                for t in (2 * st, 2 * st + 1):
                    if t in memo_set:
                        amt = sum(coeffs[t][j] * stored[j]
                                  for j in range(5)) % MOD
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


def metrics(steps, basis):
    masks = [st[0] for st in steps]
    pin_changes = sum(sum(1 for a, b in zip(masks[i], masks[i + 1])
                          if a != b) for i in range(6))
    pinky = sum(1 for st in steps for w in st[1:] if w in ('BL', 'BR'))
    ws = sorted(sum(1 for v in vec if v) for vec in basis)
    all_pm1 = all(v % MOD in (1, MOD - 1) for vec in basis for v in vec if v)
    return {"pin_changes": pin_changes, "pinky": pinky,
            "weight_dist": ws, "max_len": ws[-1], "all_pm1": all_pm1}
