"""Part A (strengthened route) + Part B data for pin_pinky_proof.md.

A1. Column lemma check: for every (mask, wheel), the full turn column
    depends only on (mask, bit of wheel). => <= 2 distinct columns
    per mask, A(m) (bit-1 wheels) and B(m) (bit-0 wheels).
    Corollaries: a step with equal-bit wheels repeats a column;
    two steps sharing a mask repeat both columns; masks 0000/1111
    offer only one column. Any of these makes T singular, so every
    valid scheme has 7 pairwise-distinct masks from the 14
    non-degenerate masks. Also explains |STEP_TYPES| = 36.
A2. All C(14,7) = 3432 seven-subsets of the non-degenerate masks:
    exact TSP-path (Held-Karp); min, distribution, Gray-orderable
    sets (TSP == 6, i.e. orderable with all adjacent Hamming
    distances == 1), count + Aut(Q4) orbit count.
A3. Census cross-checks (recording re-run, validated against
    weight_proof_enum.json; V4 expansion to 15792 concrete):
    masks used subset of the 14; distinct-mask count distribution;
    census sets subset of the 3432; per-set bound pins >= TSP(S)
    and its tightness; pins/pinky minima.
B.  Top-wheel identity verification (over Z) for the pinky lemma,
    census pinky distribution, pinky==2 bottom-turn positions.

Outputs pin_pinky_proof_data.json; prints summary.
"""
import sys, json, time, itertools, random
sys.path.insert(0, '.')
from collections import Counter
from clock_model import COORDS
from matrix import *
from noflip_lib import *
from weight_lib import steps_T_S_fast
from weight_proof_lib import STEP_TYPES, rows_key, pattern_columns
from weight_proof_fast import check_scheme_types
import weight_proof_enum as we

t00 = time.time()
NT = len(STEP_TYPES)
BOT = ("BL", "BR")
CORNERS4 = ["TL", "TR", "BL", "BR"]
CI = {c: i for i, c in enumerate(COORDS)}
ALL_MASKS = list(itertools.product((0, 1), repeat=4))
NONDEGEN = [m for m in ALL_MASKS if m not in ((0, 0, 0, 0), (1, 1, 1, 1))]


def mint(mask):
    v = 0
    for b in mask:
        v = (v << 1) | b
    return v


def mstr(mask):
    return "".join(str(b) for b in mask)


# ================================================================ A1 lemma
print("== A1: column lemma ==", flush=True)
col_of = {}
groups = {}
for m in ALL_MASKS:
    for w in CORNERS4:
        c = pattern_columns(m, w)[0]
        col_of[(m, w)] = c
        groups.setdefault((m, m[CORNERS4.index(w)]), set()).add(c)
lemma_ok = all(len(v) == 1 for v in groups.values())
n_distinct_cols = len({c for c in col_of.values()})
print(f"(mask,bit) groups: {len(groups)}, each with exactly 1 column: "
      f"{lemma_ok}; distinct turn columns overall: {n_distinct_cols}")
assert lemma_ok
A_col = {m: next(iter(groups[(m, 1)])) for m in ALL_MASKS if (m, 1) in groups}
B_col = {m: next(iter(groups[(m, 0)])) for m in ALL_MASKS if (m, 0) in groups}
# same-mask A != B for non-degenerate masks? (not needed, but informative)
ab_same = [mstr(m) for m in NONDEGEN if A_col[m] == B_col[m]]
print(f"non-degenerate masks with A(m)==B(m): {ab_same}")
# catalog size identity: sum over masks of realizable column pairs
pair_count = 0
for m in ALL_MASKS:
    k = sum(m)
    pairs = set()
    for w1, w2 in itertools.combinations(CORNERS4, 2):
        pairs.add(tuple(sorted((col_of[(m, w1)], col_of[(m, w2)]))))
    pair_count += len(pairs)
print(f"sum over masks of distinct column pairs: {pair_count} "
      f"(catalog STEP_TYPES = {NT})")
# which catalog types are degenerate ({A,A} or {B,B})?
degen_types = 0
mixed_types = 0
for t in STEP_TYPES:
    c1, c2 = t["full"]
    if c1 == c2:
        degen_types += 1
    else:
        mixed_types += 1
print(f"catalog types: mixed-column {mixed_types}, degenerate "
      f"(repeated column) {degen_types}")

# ================================================================ A2: C(14,7)
print("== A2: all C(14,7) subsets ==", flush=True)


def tsp_path(states):
    S = sorted(states)
    n = len(S)
    d = [[bin(a ^ b).count("1") for b in S] for a in S]
    INF = float("inf")
    dp = {(1 << j, j): 0 for j in range(n)}
    par = {}
    for size in range(2, n + 1):
        for subset in itertools.combinations(range(n), size):
            bits = sum(1 << j for j in subset)
            for j in subset:
                prev = bits ^ (1 << j)
                best, arg = INF, None
                for k in subset:
                    if k != j:
                        v = dp.get((prev, k), INF) + d[k][j]
                        if v < best:
                            best, arg = v, k
                dp[(bits, j)] = best
                par[(bits, j)] = arg
    full = (1 << n) - 1
    j = min(range(n), key=lambda j: dp[(full, j)])
    cost = dp[(full, j)]
    order, bits = [], full
    while True:
        order.append(S[j])
        if bits == (1 << j):
            break
        pj = par[(bits, j)]
        bits ^= (1 << j)
        j = pj
    return cost, list(reversed(order))


nd_ints = [mint(m) for m in NONDEGEN]
tsp_all = {}
for S in itertools.combinations(nd_ints, 7):
    tsp_all[frozenset(S)] = tsp_path(list(S))
tsp_dist_all = Counter(v[0] for v in tsp_all.values())
gray_sets = [S for S, v in tsp_all.items() if v[0] == 6]
print(f"C(14,7) = {len(tsp_all)} sets; TSP distribution: "
      f"{dict(sorted(tsp_dist_all.items()))}")
print(f"Gray-orderable (TSP==6): {len(gray_sets)}")

# Aut(Q4) orbits of the Gray family: signed permutations (384)
def aut_images(S):
    imgs = set()
    for perm in itertools.permutations(range(4)):
        for signs in itertools.product((0, 1), repeat=4):
            img = set()
            for x in S:
                bits = [(x >> (3 - i)) & 1 for i in range(4)]
                nb = [bits[perm[i]] ^ signs[i] for i in range(4)]
                v = 0
                for b in nb:
                    v = (v << 1) | b
                img.add(v)
            imgs.add(frozenset(img))
    return imgs


canon_seen = set()
gray_orbits = 0
for S in gray_sets:
    if S in canon_seen:
        continue
    gray_orbits += 1
    canon_seen |= aut_images(S)
print(f"Gray family up to Aut(Q4) (384 elements): {gray_orbits} orbits; "
      f"orbit sizes sum check: {len(canon_seen)}")

tommy_set = frozenset({0b0010, 0b0100, 0b0101, 0b0110, 0b0111,
                       0b1010, 0b1110})
print(f"Tommy set in Gray family: {tommy_set in set(gray_sets)}; "
      f"its TSP: {tsp_all[tommy_set][0]}")

# ================================================================ census
print("== census recording re-run ==", flush=True)
records = []


def rec_leaf(self, chosen, nonclean):
    self.leaves += 1
    assert nonclean == 5
    types = [STEP_TYPES[i] for i in chosen]
    steps = [(t["mask"], t["wheels"][0], t["wheels"][1]) for t in types]
    r = steps_T_S_fast(steps)
    assert r is not None
    Tf, T, S = r
    ok, nc, clean = check_scheme_types(types)
    assert ok and nc == 5
    rows = [S[i] for i in range(14) if i not in clean]
    if min_generators(rows) != 5:
        self.mingens_bad += 1
        return
    self.valid += 1
    k1 = rows_key(rows)
    k1s = json.dumps(k1)
    ent = self.key1.setdefault(k1s, {"count": 0, "example": list(chosen)})
    ent["count"] += 1
    records.append(list(chosen))


we.Enum.leaf = rec_leaf
st = {"key1": {}}
shards = [(t7, t6) for t7 in we.CANON7 for t6 in range(NT)]
tot_valid = 0
for (t7, t6) in shards:
    en = we.run_shard(st, t7, t6)
    tot_valid += en.valid
saved = json.load(open("weight_proof_enum.json"))
assert tot_valid == 3948 == saved["valid"]
assert st["key1"] == saved["key1"], "CENSUS MISMATCH"
print(f"census validated: {tot_valid} orbits [{time.time()-t00:.0f}s]",
      flush=True)


def steps_of(tidx):
    return [(STEP_TYPES[i]["mask"], STEP_TYPES[i]["wheels"][0],
             STEP_TYPES[i]["wheels"][1]) for i in tidx]


def scheme_stats(tidx):
    steps = steps_of(tidx)
    masks = [mint(s[0]) for s in steps]
    pins = sum(bin(a ^ b).count("1") for a, b in zip(masks, masks[1:]))
    botpos = [(si + 1, w) for si, s in enumerate(steps)
              for w in s[1:] if w in BOT]
    return masks, pins, botpos


concrete = []
for rec in records:
    imgs = {tuple(we.SYM_ACTION[g][ti] for ti in rec) for g in we.SYMS}
    assert len(imgs) == 4
    concrete.extend(imgs)
print(f"concrete schemes: {len(concrete)}")

# A3 cross-checks
masks_used = Counter()
dist_k_rep = Counter()
dist_k_conc = Counter()
census_sets = Counter()
gap_dist = Counter()
tight_sets = set()
pins_dist = Counter()
for rec in records:
    masks, _, _ = scheme_stats(rec)
    dist_k_rep[len(set(masks))] += 1
for img in concrete:
    masks, pins, _ = scheme_stats(img)
    S = frozenset(masks)
    dist_k_conc[len(S)] += 1
    census_sets[S] += 1
    pins_dist[pins] += 1
    for x in masks:
        masks_used[x] += 1
    gap = pins - tsp_all[S][0]
    gap_dist[gap] += 1
    if gap == 0:
        tight_sets.add(S)
degen_used = [x for x in masks_used if x in (0, 15)]
sets_not_in_family = [S for S in census_sets if S not in tsp_all]
print(f"masks used in census: {len(masks_used)} distinct; "
      f"degenerate (0000/1111) used: {degen_used}")
print(f"distinct-mask count dist (orbits): {dict(dist_k_rep)}")
print(f"distinct-mask count dist (concrete): {dict(dist_k_conc)}")
print(f"census distinct sets: {len(census_sets)}; "
      f"not among the 3432: {len(sets_not_in_family)}")
print(f"gap pins-TSP(S) dist: {dict(sorted(gap_dist.items()))}; "
      f"sets attaining gap 0: {len(tight_sets)} of {len(census_sets)}")
print(f"pins dist (concrete): {dict(sorted(pins_dist.items()))}")
census_tsp = Counter(tsp_all[S][0] for S in census_sets)
print(f"TSP dist over census sets: {dict(sorted(census_tsp.items()))}")

# ================================================================ Part B
print("== Part B ==", flush=True)
bad = []
for m in ALL_MASKS:
    for w in ("TL", "TR"):
        col = pattern_columns(m, w)[0]
        if col[CI["U"]] != col[CI["C"]] or col[CI["c"]] != col[CI["d"]]:
            bad.append((m, w))
print(f"top-wheel identity violations over Z: {len(bad)} (of 32)")
assert not bad

pinky_dist = Counter()
p2_pos, p2_wheels, p2_steps = Counter(), Counter(), Counter()
for img in concrete:
    _, _, botpos = scheme_stats(img)
    pinky_dist[len(botpos)] += 1
    if len(botpos) == 2:
        (s1, w1), (s2, w2) = botpos
        p2_pos[(s1, w1, s2, w2)] += 1
        p2_wheels[tuple(sorted((w1, w2)))] += 1
        p2_steps[(s1, s2)] += 1
print(f"pinky dist (concrete): {dict(sorted(pinky_dist.items()))}")
print(f"pinky==2: total {pinky_dist[2]}; wheels {dict(p2_wheels)}; "
      f"steps {dict(sorted(p2_steps.items()))}")

out = {
    "A1": {"lemma_ok": lemma_ok,
           "distinct_columns": n_distinct_cols,
           "catalog_pair_sum": pair_count,
           "ab_same_masks": ab_same,
           "degen_types": degen_types, "mixed_types": mixed_types},
    "A2": {"n_sets": len(tsp_all),
           "tsp_dist": dict(sorted(tsp_dist_all.items())),
           "min_tsp": min(tsp_dist_all),
           "gray_count": len(gray_sets),
           "gray_aut_orbits": gray_orbits,
           "tommy_set_gray": tommy_set in set(gray_sets),
           "tommy_path": [f"{x:04b}" for x in tsp_all[tommy_set][1]]},
    "A3": {"masks_used": sorted(f"{x:04b}" for x in masks_used),
           "degen_used": degen_used,
           "dist_k_rep": dict(dist_k_rep),
           "dist_k_conc": dict(dist_k_conc),
           "census_sets": len(census_sets),
           "sets_not_in_family": len(sets_not_in_family),
           "gap_dist": dict(sorted(gap_dist.items())),
           "tight_sets": len(tight_sets),
           "pins_dist": dict(sorted(pins_dist.items())),
           "census_tsp_dist": dict(sorted(census_tsp.items()))},
    "B": {"identity_violations": len(bad),
          "pinky_dist": dict(sorted(pinky_dist.items())),
          "pinky2_wheels": {str(k): v for k, v in p2_wheels.items()},
          "pinky2_steps": {str(k): v for k, v in p2_steps.items()},
          "pinky2_positions": {str(k): v for k, v in
                               sorted(p2_pos.items(), key=lambda kv: -kv[1])}},
}
with open("pin_pinky_proof_data.json", "w") as f:
    json.dump(out, f, indent=1)
print(f"data written [{time.time()-t00:.0f}s]")
print("DONE")
