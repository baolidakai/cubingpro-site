"""Funnel counts: from raw mask candidates down to the legal
fully-simultaneous 5-memo no-flip 7-simul schemes with pins == 6
(Gray mask order) and pinky == 2.

Layers:
  0. C(14,7) = 3432 unordered 7-subsets of the 14 non-degenerate masks;
     TSP distribution over all of them (Held-Karp, exact) -> TSP==6: 788.
  1. Ordered Gray mask sequences: 7 distinct masks from the 14,
     adjacent Hamming distance exactly 1.
  2. Type sequences: layer-1 sequences with each step's mask replaced
     by one of its STEP_TYPES entries (weight_proof_lib, 36 types).
  3. Of layer 2: pinky == 2 (bottom BL/BR turns over the 14 turns,
     wheels as stored in STEP_TYPES).
  4. Of layer 3: census validity (steps_T_S_fast invertible +
     check_scheme_types nonclean == 5 + min_generators == 5),
     computed by a backward DFS replicating check_scheme_types'
     incremental state with pruning (column independence mod 2/3,
     nonclean <= 5, bottom budget, mask distinctness, Gray adjacency).
     Cross-checked set-wise against subspace_pins6_full.json.
"""
import sys, json, itertools, time
sys.path.insert(0, '.')
from collections import Counter, defaultdict
from weight_proof_lib import STEP_TYPES
from weight_proof_fast import (check_scheme_types, sigs_step_check,
                               f2_insert, f3_insert, col_mask2)
from weight_lib import steps_T_S_fast
from matrix import min_generators

t00 = time.time()
OUT = {}

# ------------------------------------------------------------ masks
ALL16 = list(itertools.product((0, 1), repeat=4))
MASKS14 = [m for m in ALL16 if m not in ((0, 0, 0, 0), (1, 1, 1, 1))]
assert len(MASKS14) == 14


def ham(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


ADJ = {m: [n for n in MASKS14 if ham(m, n) == 1] for m in MASKS14}

# ------------------------------------------------- layer 0: TSP over sets
def tsp_of(s):
    """Exact shortest Hamiltonian path over a 7-tuple of masks (Held-Karp)."""
    n = len(s)
    D = [[ham(s[i], s[j]) for j in range(n)] for i in range(n)]
    INF = float('inf')
    dp = [[INF] * n for _ in range(1 << n)]
    for j in range(n):
        dp[1 << j][j] = 0
    for S in range(1 << n):
        for j in range(n):
            cur = dp[S][j]
            if cur == INF or not (S >> j) & 1:
                continue
            for k in range(n):
                if (S >> k) & 1:
                    continue
                v = cur + D[j][k]
                if v < dp[S | (1 << k)][k]:
                    dp[S | (1 << k)][k] = v
    return min(dp[(1 << n) - 1])


tsp_dist = Counter()
sets6 = []
for s in itertools.combinations(MASKS14, 7):
    t = tsp_of(s)
    tsp_dist[t] += 1
    if t == 6:
        sets6.append(frozenset(s))
OUT['layer0'] = {
    'total_sets': sum(tsp_dist.values()),
    'tsp_distribution': {str(k): v for k, v in sorted(tsp_dist.items())},
    'tsp6_sets': len(sets6),
}
print(f"layer0: total={OUT['layer0']['total_sets']} "
      f"tsp_dist={dict(sorted(tsp_dist.items()))} tsp6={len(sets6)} "
      f"[{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------- layer 1: Gray mask sequences
seqs = []

def dfs_seq(path, used):
    if len(path) == 7:
        seqs.append(tuple(path))
        return
    for n in ADJ[path[-1]]:
        if n not in used:
            used.add(n)
            path.append(n)
            dfs_seq(path, used)
            path.pop()
            used.remove(n)


for m in MASKS14:
    dfs_seq([m], {m})

perset = Counter(frozenset(s) for s in seqs)
assert set(perset) == set(sets6), "Gray-orderable sets != TSP==6 sets"
OUT['layer1'] = {
    'gray_sequences': len(seqs),
    'sets_with_gray_ordering': len(perset),
    'orderings_per_set_dist': dict(sorted(Counter(perset.values()).items())),
    'avg_orderings_per_set': len(seqs) / len(perset),
}
print(f"layer1: gray_sequences={len(seqs)} sets={len(perset)} "
      f"avg={len(seqs)/len(perset):.4f} [{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------- layers 2-3: types and pinky
types_by_mask = defaultdict(list)
for i, t in enumerate(STEP_TYPES):
    types_by_mask[t['mask']].append(i)

def bottom(t):
    return sum(1 for w in t['wheels'] if w in ('BL', 'BR'))

OUT['types_per_mask'] = {
    ''.join(map(str, m)): {
        'n_types': len(types_by_mask[m]),
        'bottom_dist': dict(sorted(Counter(
            bottom(STEP_TYPES[i]) for i in types_by_mask[m]).items())),
        'wheel_pairs': [list(STEP_TYPES[i]['wheels'])
                        for i in types_by_mask[m]],
    } for m in MASKS14
}

L2 = 0
L3 = 0
for s in seqs:
    prod = 1
    poly = [1, 0, 0]  # coeffs of x^0..x^2 (truncated; exponents >= 0)
    for m in s:
        idxs = types_by_mask[m]
        prod *= len(idxs)
        bc = Counter(bottom(STEP_TYPES[i]) for i in idxs)
        npoly = [0, 0, 0]
        for d in range(3):
            if poly[d] == 0:
                continue
            for b in (0, 1, 2):
                if d + b <= 2:
                    npoly[d + b] += poly[d] * bc.get(b, 0)
        poly = npoly
    L2 += prod
    L3 += poly[2]
OUT['layer2'] = {'type_sequences': L2}
OUT['layer3'] = {'type_sequences_pinky2': L3}
print(f"layer2: type_sequences={L2}  layer3: pinky2={L3} "
      f"[{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------- layer 4: validity, pruned DFS
BOTTOM = [bottom(t) for t in STEP_TYPES]
valid = []
nodes = [0]

def dfs_bwd(s, chosen, used_masks, bottoms, sigs, b2, b3, nonclean, clean):
    nodes[0] += 1
    if s < 0:
        if nonclean != 5 or bottoms != 2:
            return
        types = [STEP_TYPES[chosen[i]] for i in range(7)]
        # exact census leaf test
        ok, nc, cl = check_scheme_types(types)
        assert ok and nc == 5 and cl == clean, (ok, nc, cl, clean)
        steps = [(t['mask'], t['wheels'][0], t['wheels'][1]) for t in types]
        r = steps_T_S_fast(steps)
        if r is None:
            return
        Tf, T, S = r
        rows = [S[i] for i in range(14) if i not in clean]
        if len(rows) == 5 and min_generators(rows) == 5:
            valid.append(tuple(chosen[i] for i in range(7)))
        return
    next_mask = STEP_TYPES[chosen[s + 1]]['mask'] if s < 6 else None
    for ti, t in enumerate(STEP_TYPES):
        m = t['mask']
        if m in used_masks:
            continue
        if next_mask is not None and ham(m, next_mask) != 1:
            continue
        nb = bottoms + BOTTOM[ti]
        if nb > 2:
            continue
        bb2, bb3, okf = b2, b3, True
        for col in t['full']:
            bb2n = f2_insert(bb2, col_mask2(col))
            if bb2n is None:
                okf = False
                break
            bb2 = bb2n
            bb3n = f3_insert(bb3, col)
            if bb3n is None:
                okf = False
                break
            bb3 = bb3n
        if not okf:
            continue
        cA, cB, nsigs = sigs_step_check(sigs, t['front'][0], t['front'][1])
        nnc = nonclean + (0 if cA else 1) + (0 if cB else 1)
        if nnc > 5:
            continue
        nclean = set(clean)
        if cA:
            nclean.add(2 * s)
        if cB:
            nclean.add(2 * s + 1)
        chosen[s] = ti
        dfs_bwd(s - 1, chosen, used_masks | {m}, nb, nsigs, bb2, bb3,
                nnc, nclean)
        del chosen[s]


sigs0 = tuple(b"" for _ in range(9))
dfs_bwd(6, {}, frozenset(), 0, sigs0, {}, {}, 0, set())
OUT['layer4'] = {'valid_schemes': len(valid),
                 'valid_type_sequences': sorted(valid),
                 'dfs_nodes': nodes[0]}
print(f"layer4: valid={len(valid)} dfs_nodes={nodes[0]} "
      f"[{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------- cross-check vs known 8
known = set()
sub = json.load(open('subspace_pins6_full.json'))
for o in sub['orbits']:
    for sch in o['schemes']:
        if sch['pinky'] == 2:
            known.add(tuple(sch['types']))
mine = set(valid)
OUT['crosscheck'] = {
    'known_pinky2_schemes': len(known),
    'set_equal': mine == known,
    'only_mine': sorted(mine - known),
    'only_known': sorted(known - mine),
}
print(f"crosscheck: known={len(known)} equal={mine == known} "
      f"[{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------- anchor alignment: census sets
# Authoritative values: pin_pinky_proof_data.json (proof2 run, concrete
# scheme level). pin_pinky_proof_results.json is the older orbit-level
# file (94 rep sets) and is NOT the anchor source.
pp = json.load(open('pin_pinky_proof_data.json'))
OUT['anchors'] = {
    'census_distinct_sets': pp['A3']['census_sets'],
    'census_sets_tsp_dist': {k: v for k, v in
                             pp['A3']['census_tsp_dist'].items()},
    'census_sets_tsp6': pp['A3']['census_tsp_dist']['6'],
    'census_concrete_schemes': pp['A3']['dist_k_conc']['7'],
    'census_concrete_pins6': pp['A3']['pins_dist']['6'],
}
print(f"anchors: census_sets={OUT['anchors']['census_distinct_sets']} "
      f"tsp6={OUT['anchors']['census_sets_tsp6']} "
      f"concrete={OUT['anchors']['census_concrete_schemes']} "
      f"pins6={OUT['anchors']['census_concrete_pins6']} "
      f"[{time.time()-t00:.0f}s]", flush=True)

with open('funnel_counts.json', 'w') as f:
    json.dump(OUT, f, indent=1)
print(f"DONE [{time.time()-t00:.0f}s]")
