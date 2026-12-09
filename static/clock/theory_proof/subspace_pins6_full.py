"""Full listing: EVERY orbit with pins == 6 exactly, both calibres.

Same Phase-2 census machinery and calibration as subspace_6_2.py
(3,948 orbits, validated item-by-item against weight_proof_enum.json),
but the filter is the user's hard constraint pins == 6 ALONE: no pinky
cap. Every orbit in the space gets the full treatment:

  - canon id, own_weight (calibre A), module_weight (calibre B),
  - ALL concrete V4 images (type sequences), each with its pinky
    (pins is V4-invariant, asserted per image),
  - one representative (Tommy's published steps for Tommy's orbit,
    else a minimum-pinky image) fully checked: verify_basis 1000/1000
    with the scheme's own 5 rows as basis and solve_coeffs asserted
    to be unit vectors (zero assembly), within-step order-independence
    7/7 (full_check_steps copied from subspace_6_2.py).

Also: (own_weight x pinky) and (module_weight x pinky) orbit-count
grids over the pins == 6 space, cross-validated point-by-point
against ownrows_pareto.json (A) and pareto_data.json (B), and an
explicit check that the pinky == 2 slice is exactly the two known
orbits (Tommy own 22 / canon 3a4bf61aafa8 own 24).

Guard: if the pins == 6 space unexpectedly has > 200 orbits, print
the totals and stop before the per-orbit full checks.

Outputs subspace_pins6_full.json (subspace_pins6_full.md is written
by subspace_pins6_full_md.py).
"""
import sys, json, time, random
sys.path.insert(0, '.')
import numpy as np
from collections import Counter
from clock_model import *
from matrix import *
from noflip_lib import *
from simul_search import row_formula, clean_map, wit_amount
from weight_lib import (steps_T_S_fast, screen, solve_coeffs,
                        verify_basis)
from weight_proof_lib import (STEP_TYPES, rows_key, pattern_columns)
import weight_proof_enum as we
from weight_proof_fast import check_scheme_types

t00 = time.time()
NT = len(STEP_TYPES)
SUB_PINS = 6
ORBIT_GUARD = 200


def steps_of(types_idx):
    return [(STEP_TYPES[i]["mask"], STEP_TYPES[i]["wheels"][0],
             STEP_TYPES[i]["wheels"][1]) for i in types_idx]


def ergo(steps):
    masks = [s[0] for s in steps]
    pins = sum(sum(1 for a, b in zip(masks[i], masks[i + 1]) if a != b)
               for i in range(6))
    pinky = sum(1 for s in steps for w in s[1:] if w in ("BL", "BR"))
    return pins, pinky


# ------------------------------------------------------------ calibration
key2w = {k: tuple(v) for k, v in json.load(open("pareto_key2w.json")).items()}


def own_rows_info(steps):
    r = screen(steps)
    assert r is not None
    memo = list(r["memo_set"])
    dist = sorted(sum(1 for v in r["S"][t] if v % 12) for t in memo)
    return {"own_weight": sum(dist), "dist": dist,
            "memo_turns": [t + 1 for t in memo]}


BY_COLS = {}
for i, t in enumerate(STEP_TYPES):
    BY_COLS[tuple(sorted([t["full"][0], t["full"][1]]))] = i


def type_index_of_step(step):
    mask, w1, w2 = step
    c1 = pattern_columns(mask, w1)[0]
    c2 = pattern_columns(mask, w2)[0]
    return BY_COLS[tuple(sorted([c1, c2]))]


import weight_proof_certify as wc
CERT = json.load(open("weight_proof_certify.json"))


def module_weight_of_steps(steps):
    r = screen(steps)
    assert r is not None
    rows = [r["S"][i] for i in r["memo_set"]]
    cm, _minw = wc.canonical_span([tuple(x) for x in rows])
    return CERT["canon"][cm]["optimum"]


cal_tommy_own = own_rows_info(TOMMY_STEPS)
cal_tommy_mod = module_weight_of_steps(TOMMY_STEPS)
tp, tpk = ergo(TOMMY_STEPS)
assert cal_tommy_own["own_weight"] == 22 and cal_tommy_own["dist"] == [2, 2, 4, 7, 7]
assert cal_tommy_mod == 18, cal_tommy_mod
assert (tp, tpk) == (6, 2)
print(f"calibration Tommy: own=22 dist=[2,2,4,7,7], module=18, "
      f"pins=6 pinky=2 OK [{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------------------------ recording enum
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
    mw, canon = key2w[k1s]
    records.append({
        "types": list(chosen),
        "key1": k1s,
        "memo": tuple(i for i in range(14) if i not in clean),
        "own_weight": sum(1 for row in rows for v in row if v % 12 != 0),
        "own_dist": sorted(sum(1 for v in row if v % 12) for row in rows),
        "module_weight": mw,
        "canon": canon,
    })


we.Enum.leaf = rec_leaf
st = {"key1": {}}
shards = [(t7, t6) for t7 in we.CANON7 for t6 in range(NT)]
tot_valid = 0
for (t7, t6) in shards:
    en = we.run_shard(st, t7, t6)
    tot_valid += en.valid
saved = json.load(open("weight_proof_enum.json"))
assert tot_valid == 3948 == saved["valid"]
assert st["key1"] == saved["key1"], "CENSUS MISMATCH vs saved enum"
assert set(key2w) == set(st["key1"])
print(f"census validated: 3948 orbits, row-sets identical "
      f"[{time.time()-t00:.0f}s]", flush=True)


def sym_images_types(types_idx):
    out = {}
    for name in we.SYMS:
        img = tuple(we.SYM_ACTION[name][ti] for ti in types_idx)
        out[img] = img
    return list(out.values())


# ------------------------------------------------------------ points, both calibres
pointsA = {}   # (own_w, pins, pinky) -> {concrete, orbits}
pointsB = {}   # (mod_w, pins, pinky) -> {concrete, orbits}
orbit_size_total = 0
for rec in records:
    steps = steps_of(rec["types"])
    pins0, _ = ergo(steps)
    rec["pins"] = pins0
    imgs = sym_images_types(rec["types"])
    orbit_size_total += len(imgs)
    rec["orbit_size"] = len(imgs)
    rec["orbit_key"] = min(imgs)
    cnt = Counter()
    for img in imgs:
        p_i, pk_i = ergo(steps_of(img))
        assert p_i == pins0, "pin_changes not invariant under SYM_ACTION"
        cnt[pk_i] += 1
    rec["pinky_variants"] = {str(k): v for k, v in cnt.items()}
    for pk, c in cnt.items():
        for pts, w in ((pointsA, rec["own_weight"]),
                       (pointsB, rec["module_weight"])):
            agg = pts.setdefault((w, pins0, pk), {"concrete": 0, "orbits": 0})
            agg["concrete"] += c
            agg["orbits"] += 1

total_concrete = sum(a["concrete"] for a in pointsA.values())
assert total_concrete == orbit_size_total == 15792
assert sum(a["concrete"] for a in pointsB.values()) == 15792
print(f"points built: A {len(pointsA)}, B {len(pointsB)} "
      f"[{time.time()-t00:.0f}s]", flush=True)

# ------------------------------------------------- the pins == 6 space
space = [r for r in records if r["pins"] == SUB_PINS]
space_concrete = sum(r["orbit_size"] for r in space)
print(f"PINS==6 SPACE: {len(space)} orbits, {space_concrete} concrete "
      f"schemes", flush=True)
for r in sorted(space, key=lambda r: (r["own_weight"], r["canon"])):
    print(f"  orbit own={r['own_weight']} module={r['module_weight']} "
          f"canon={r['canon']} pinky_variants={r['pinky_variants']} "
          f"size={r['orbit_size']} types={r['types']}", flush=True)

# distribution grids over the space (orbit counted in a cell iff it has
# >= 1 concrete image at that pinky; concrete = images at that pinky)
def grid(pts, wkey):
    g = {}
    for (w, p, pk), a in sorted(pts.items()):
        if p == SUB_PINS:
            g[str((w, pk))] = a
    return g


gridA = grid(pointsA, "own_weight")
gridB = grid(pointsB, "module_weight")
print("gridA (own_weight, pinky):", gridA, flush=True)
print("gridB (module_weight, pinky):", gridB, flush=True)

# cross-validate the pins==6 points against previously published tables
prevA = json.load(open("ownrows_pareto.json"))["points"]
prevB = json.load(open("pareto_data.json"))["points"]
for pts, prev, tag in ((pointsA, prevA, "A/own-rows"),
                       (pointsB, prevB, "B/module")):
    for key, a in pts.items():
        if key[1] == SUB_PINS:
            assert prev[str(key)] == a, (tag, key, a, prev[str(key)])
    for ks, a in prev.items():
        k = eval(ks)
        if k[1] == SUB_PINS:
            assert pts[k] == a, (tag, k)
print("pins==6 points cross-validated EXACTLY against "
      "ownrows_pareto.json and pareto_data.json", flush=True)

# pinky == 2 slice: must be exactly the two known orbits
slice2 = [r for r in space if "2" in r["pinky_variants"]]
slice2_canons = sorted(r["canon"] for r in slice2)
print(f"pinky==2 slice: {len(slice2)} orbits, canons {slice2_canons}",
      flush=True)
assert slice2_canons == ["36069df7a59f", "3a4bf61aafa8"], slice2_canons
assert sorted(r["own_weight"] for r in slice2) == [22, 24]

fullA = Counter(r["own_weight"] for r in records)
fullB = Counter(r["module_weight"] for r in records)

if len(space) > ORBIT_GUARD:
    print(f"GUARD TRIPPED: {len(space)} orbits > {ORBIT_GUARD}; "
          f"stopping before per-orbit full checks", flush=True)
    sys.exit(3)

# ------------------------------------------------- within-step simultaneity
def apply_turn(dstate, Tf, t, amt):
    return {L: (dstate[L] + Tf[L][t] * amt) % MOD for L in LETTERS}


def simultaneity_test(steps, n_trials=300, seed=20261122):
    r = screen(steps)
    assert r is not None
    Tf, S = r["Tf"], r["S"]
    clean = clean_map(Tf, S)
    memo_set = set(r["memo_set"])
    sym = {}
    for t in range(14):
        if t in memo_set:
            continue
        p = t + 1 if t % 2 == 0 else t - 1
        w = clean[t][0]
        if w[0] == 'eye':
            sym[t] = (Tf[w[1]][p] % MOD == 0)
        else:
            sym[t] = ((Tf[w[1]][p] - Tf[w[2]][p]) % MOD == 0)
    rnd = random.Random(seed)
    fails = {s: Counter() for s in range(7)}
    first_fail = {}
    for _ in range(n_trials):
        scr = [rnd.randrange(12) for _ in range(14)]
        state = scramble_state(scr)
        s0 = coords_of(state)
        d = dials(state)
        for s in range(7):
            i, j = 2 * s, 2 * s + 1
            dstart = dict(d)

            def amt(t, ds):
                if t in memo_set:
                    return sum(S[t][k] * s0[k] for k in range(14)) % MOD
                return wit_amount(clean[t][0], ds)
            ai, aj = amt(i, dstart), amt(j, dstart)
            aj_after_i = amt(j, apply_turn(dstart, Tf, i, ai))
            ai_after_j = amt(i, apply_turn(dstart, Tf, j, aj))
            if aj_after_i != aj:
                fails[s][f"x{j+1} changed after x{i+1} first"] += 1
                first_fail.setdefault(s, f"x{j+1}: {aj} -> {aj_after_i}")
            if ai_after_j != ai:
                fails[s][f"x{i+1} changed after x{j+1} first"] += 1
                first_fail.setdefault(s, f"x{i+1}: {ai} -> {ai_after_j}")
            d = apply_turn(apply_turn(dstart, Tf, i, ai), Tf, j, aj)
    per_step = []
    for s in range(7):
        i, j = 2 * s, 2 * s + 1
        sym_ok = all(sym.get(t, True) for t in (i, j))
        num_ok = not fails[s]
        per_step.append({
            "step": s + 1, "turns": [i + 1, j + 1],
            "symbolic_partner_invariant": sym_ok,
            "numeric_trials": n_trials,
            "numeric_fails": dict(fails[s]),
            "first_fail": first_fail.get(s),
            "pass": sym_ok and num_ok,
        })
    return per_step, all(p["pass"] for p in per_step)


def full_check_steps(steps):
    r = screen(steps)
    assert r is not None
    Tf, S = r["Tf"], r["S"]
    clean = clean_map(Tf, S)
    memo = list(r["memo_set"])
    basis = [list(S[t]) for t in memo]
    coeffs = {}
    for pos, t in enumerate(memo):
        a = solve_coeffs(basis, S[t])
        unit = [1 if j == pos else 0 for j in range(5)]
        assert [x % 12 for x in a] == unit, \
            f"own-rows coeffs for x{t+1} not a unit vector: {a}"
        coeffs[t] = a
    n_ok = verify_basis(Tf, S, clean, set(memo), basis, coeffs)
    per_step, sim_ok = simultaneity_test(steps)
    pins, pinky = ergo(steps)
    dist = sorted(sum(1 for v in S[t] if v % 12) for t in memo)
    return {
        "steps": [[list(s[0]), s[1], s[2]] for s in steps],
        "pins": pins, "pinky": pinky,
        "own_weight": sum(dist), "own_dist": dist,
        "memo_turns": [t + 1 for t in memo],
        "own_formulas": {f"x{t+1}": row_formula(S[t]) for t in memo},
        "witnesses": {f"x{t+1}": (["eye", clean[t][0][1]] if
                                  clean[t][0][0] == 'eye' else
                                  ["match", clean[t][0][1],
                                   clean[t][0][2]])
                      for t in range(14) if t not in set(memo)},
        "verify_basis_own_rows": {"scrambles": 1000, "passed": n_ok},
        "simultaneity": {"per_step": per_step, "all_pass": sim_ok},
        "pass": n_ok == 1000 and sim_ok,
    }


# ------------------------------------------------- per-orbit full listing
tommy_types = tuple(type_index_of_step(s) for s in TOMMY_STEPS)
tommy_orbit_canon = None
for r in space:
    if tommy_types in sym_images_types(r["types"]):
        tommy_orbit_canon = r["canon"]
        break
assert tommy_orbit_canon == "36069df7a59f", tommy_orbit_canon

orbits_out = []
for r in sorted(space, key=lambda r: (r["own_weight"], r["canon"])):
    imgs = sym_images_types(r["types"])
    schemes = []
    for img in imgs:
        p_i, pk_i = ergo(steps_of(img))
        assert p_i == SUB_PINS
        schemes.append({"types": list(img), "pinky": pk_i})
    schemes.sort(key=lambda s: (s["pinky"], s["types"]))
    if r["canon"] == tommy_orbit_canon:
        rep_steps = [tuple(s) for s in TOMMY_STEPS]
        rep_types = list(tommy_types)
        tag = "Tommy 真同时版本人（发布版步序）"
    else:
        rep_types = schemes[0]["types"]
        rep_steps = steps_of(rep_types)
        tag = (f"代表 = pinky 最小的具体像（pinky "
               f"{schemes[0]['pinky']}，type 序列字典序第一）")
    chk = full_check_steps(rep_steps)
    print(f"orbit canon={r['canon']} own={r['own_weight']}: rep verify "
          f"{chk['verify_basis_own_rows']['passed']}/1000 "
          f"sim={chk['simultaneity']['all_pass']} pass={chk['pass']} "
          f"rep_pinky={chk['pinky']} [{time.time()-t00:.0f}s]", flush=True)
    assert chk["pass"] and chk["own_weight"] == r["own_weight"] \
        and chk["pins"] == SUB_PINS
    orbits_out.append({
        "canon": r["canon"],
        "own_weight": r["own_weight"],
        "own_dist": r["own_dist"],
        "module_weight": r["module_weight"],
        "pins": SUB_PINS,
        "pinky_variants": r["pinky_variants"],
        "scheme_count": len(schemes),
        "schemes": schemes,
        "representative": {"tag": tag, "types": rep_types, "check": chk},
    })
print(f"orbits fully checked: {len(orbits_out)}", flush=True)

out = {
    "space_definition": "pins == 6 exactly (user's hard constraint, no "
                        "other filter; pinky uncapped, counted per "
                        "concrete V4 image; pins is V4-invariant, "
                        "asserted per image, so membership is an "
                        "orbit-level property)",
    "calibres": {
        "A_own_rows": "weight = sum of nonzero coefficients of the "
                      "scheme's own 5 memo S rows (user's rule: no "
                      "memo turn assembled from other memos)",
        "B_module": "weight = certified optimum basis weight of the "
                    "residual module (weight_proof_certify.json via "
                    "pareto_key2w.json)",
    },
    "calibration": {"tommy_own_weight": 22, "tommy_module_weight": 18,
                    "tommy_pins": 6, "tommy_pinky": 2},
    "census": {"orbits": len(records), "concrete": total_concrete,
               "validated_against": "weight_proof_enum.json",
               "full_distribution_orbits": {
                   "A_own_rows": {str(k): v for k, v in sorted(fullA.items())},
                   "B_module": {str(k): v for k, v in sorted(fullB.items())}}},
    "pins6_space": {
        "orbit_count": len(orbits_out),
        "concrete_count": space_concrete,
        "distribution_own_weight_x_pinky": gridA,
        "distribution_module_weight_x_pinky": gridB,
        "grid_convention": "an orbit is counted in cell (weight, pinky) "
                           "iff it has >= 1 concrete image at that "
                           "pinky; concrete = number of such images",
        "pinky2_slice_canons": slice2_canons,
        "pinky2_slice_check": "exactly Tommy (own 22, canon "
                              "36069df7a59f) and canon 3a4bf61aafa8 "
                              "(own 24), asserted in-script",
        "cross_validation": "pins==6 points identical to "
                            "ownrows_pareto.json (A) and "
                            "pareto_data.json (B), both directions",
    },
    "orbits": orbits_out,
}
with open("subspace_pins6_full.json", "w") as f:
    json.dump(out, f, indent=1)
print(f"JSON written [{time.time()-t00:.0f}s]", flush=True)
print("DONE")
