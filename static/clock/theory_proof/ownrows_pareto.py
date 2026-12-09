"""Own-rows Pareto analysis for the full census of valid fully
simultaneous 5-memo no-flip 7-simul schemes.

CALIBRE (user's rule, 2026-11-22): a memo turn's amount may NOT be
assembled from other memos; every memo turn must directly be one
stored value. Therefore a scheme's weight is its OWN-ROWS weight:
    own_weight = total number of nonzero coefficients of the scheme's
    own 5 memo S rows (the anchored S matrix rows of its memo turns).
This is the metric of noflip_simul_weight_findings.md Task 1, where
Tommy's simultaneous edition and step-swapped Bowen both weigh 22
(distribution [2,2,4,7,7]). Module-optimum weights (pareto_data.json,
per_weight_optima.*) are a DIFFERENT calibre and are not used here
(a module canon id is recorded for frontier achievers only as an
identifier, never as a weight).

- Re-runs the Phase-2 enumeration (weight_proof_enum machinery) with
  the same recording leaf as pareto_compute.py; validates the census
  against weight_proof_enum.json (3,948 valid, identical key1).
- Calibration first: TOMMY_STEPS and step-swapped BOWEN_STEPS must
  both give own_weight 22, distribution [2,2,4,7,7] (pins 6/7,
  pinky 2/2), cross-checked against pareto_data.json refs.
- Points (own_weight, pins, pinky): pins is SYM_ACTION-invariant;
  pinky is counted per concrete V4 image (as in pareto_compute).
- Representatives: per own_weight, the (pins, pinky) Pareto point of
  that weight (representative chosen at the point minimising
  pins+pinky, then pins, then pinky; fallbacks recorded). Each
  representative is checked with basis = its OWN 5 S rows (coeffs
  must come out as unit vectors): verify_basis 1000/1000 plus the
  within-step order-independence test copied from
  per_weight_optima.py (memo amounts read from S rows directly,
  i.e. own-rows semantics).
Outputs ownrows_pareto.json and ownrows_pareto.md.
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


def steps_of(types_idx):
    return [(STEP_TYPES[i]["mask"], STEP_TYPES[i]["wheels"][0],
             STEP_TYPES[i]["wheels"][1]) for i in types_idx]


def ergo(steps):
    masks = [s[0] for s in steps]
    pins = sum(sum(1 for a, b in zip(masks[i], masks[i + 1]) if a != b)
               for i in range(6))
    pinky = sum(1 for s in steps for w in s[1:] if w in ("BL", "BR"))
    return pins, pinky


def own_rows_info(steps):
    """(own_weight, dist, memo_turns, formulas) of a step list."""
    r = screen(steps)
    assert r is not None
    memo = list(r["memo_set"])
    dist = sorted(sum(1 for v in r["S"][t] if v % 12) for t in memo)
    return {
        "own_weight": sum(dist), "dist": dist,
        "memo_turns": [t + 1 for t in memo],
        "formulas": {f"x{t+1}": row_formula(r["S"][t]) for t in memo},
    }


# ------------------------------------------------------------ calibration
pdata = json.load(open("pareto_data.json"))
SWAPPED = [BOWEN_STEPS[i] for i in (4, 1, 2, 3, 0, 5, 6)]
cal = {}
for tag, steps, exp_pins in (("tommy_simul", TOMMY_STEPS, 6),
                             ("swapped_bowen", SWAPPED, 7)):
    info = own_rows_info(steps)
    pins, pinky = ergo(steps)
    ref = pdata["refs"][tag]
    assert info["own_weight"] == 22 == ref["own_weight"], (tag, info)
    assert info["dist"] == [2, 2, 4, 7, 7], (tag, info["dist"])
    assert pins == exp_pins == ref["pins"] and pinky == 2 == ref["pinky"]
    assert info["memo_turns"] == ref["memo_turns"]
    cal[tag] = {**info, "pins": pins, "pinky": pinky,
                "point": [info["own_weight"], pins, pinky]}
    print(f"calibration {tag}: own_weight=22 dist=[2,2,4,7,7] "
          f"pins={pins} pinky={pinky} memo={info['memo_turns']} OK",
          flush=True)

# ------------------------------------------------------------ recording enum
records = []


def rec_leaf(self, chosen, nonclean):
    self.leaves += 1
    assert nonclean == 5
    types = [STEP_TYPES[i] for i in chosen]
    steps = [(t["mask"], t["wheels"][0], t["wheels"][1]) for t in types]
    r = steps_T_S_fast(steps)
    assert r is not None, "leaf T not invertible despite pruning"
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
    memo = tuple(i for i in range(14) if i not in clean)
    records.append({
        "types": list(chosen),
        "key1": k1s,
        "memo": memo,
        "rows": [[int(v) for v in row] for row in rows],
        "own_weight": sum(1 for row in rows for v in row if v % 12 != 0),
        "own_dist": sorted(sum(1 for v in row if v % 12) for row in rows),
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
print(f"census validated: 3948 orbits, row-sets identical "
      f"[{time.time()-t00:.0f}s]", flush=True)

# module canon per row-set: identifier only (NOT a weight here)
key2w = {k: tuple(v) for k, v in json.load(open("pareto_key2w.json")).items()}
assert set(key2w) == set(st["key1"])


def sym_images_types(types_idx):
    out = {}
    for name in we.SYMS:
        img = tuple(we.SYM_ACTION[name][ti] for ti in types_idx)
        out[img] = img
    return list(out.values())


# ------------------------------------------------------------ points
points = {}   # (ow, pins, pinky) -> {"concrete": n, "orbits": n}
pool = {}     # (ow, pins, pinky) -> {orbit_key: types}
rep_points = Counter()
orbit_size_total = 0
for ri, rec in enumerate(records):
    ow = rec["own_weight"]
    rec["canon"] = key2w[rec["key1"]][1]
    steps = steps_of(rec["types"])
    pins0, pinky0 = ergo(steps)
    rec["pins"], rec["pinky"] = pins0, pinky0
    rep_points[(ow, pins0, pinky0)] += 1
    imgs = sym_images_types(rec["types"])
    orbit_size_total += len(imgs)
    rec["orbit_size"] = len(imgs)
    orbit_key = min(imgs)
    cnt = Counter()
    first_img = {}
    for img in imgs:
        p_i, pk_i = ergo(steps_of(img))
        assert p_i == pins0, "pin_changes not invariant under SYM_ACTION"
        cnt[pk_i] += 1
        first_img.setdefault(pk_i, img)
    rec["pinky_variants"] = {str(k): v for k, v in cnt.items()}
    for pk, c in cnt.items():
        key = (ow, pins0, pk)
        agg = points.setdefault(key, {"concrete": 0, "orbits": 0})
        agg["concrete"] += c
        agg["orbits"] += 1
        slot = pool.setdefault(key, {})
        if orbit_key not in slot:
            slot[orbit_key] = first_img[pk]

total_concrete = sum(a["concrete"] for a in points.values())
assert total_concrete == orbit_size_total == 15792
own_orbit_dist = Counter(r["own_weight"] for r in records)
own_concrete_dist = Counter()
for (ow, p, pk), a in points.items():
    own_concrete_dist[ow] += a["concrete"]
min_own = min(own_orbit_dist)
print(f"points: {len(points)} distinct (own_weight,pins,pinky); "
      f"own_weight range {min_own}..{max(own_orbit_dist)}; "
      f"min own_weight {min_own} "
      f"(orbits {own_orbit_dist[min_own]}, "
      f"concrete {own_concrete_dist[min_own]}) "
      f"[{time.time()-t00:.0f}s]", flush=True)


def pareto(keys):
    return sorted(k for k in keys
                  if not any(o is not k and
                             all(o[d] <= k[d] for d in range(3)) and
                             any(o[d] < k[d] for d in range(3))
                             for o in keys))


all_keys = list(points.keys())
frontier3d = pareto(all_keys)
frontier3d_rep = pareto(list(rep_points.keys()))
print(f"frontier3d (concrete): {frontier3d}", flush=True)
print(f"frontier3d (orbit reps): {frontier3d_rep}", flush=True)

# frontier achievers: orbits with an image at each frontier point
achievers = {}
for key in frontier3d:
    orb = set()
    examples = []
    for rec in records:
        if rec["own_weight"] != key[0] or rec["pins"] != key[1]:
            continue
        for img in sym_images_types(rec["types"]):
            if ergo(steps_of(img))[1] == key[2]:
                orb.add(min(sym_images_types(rec["types"])))
                if len(examples) < 3:
                    examples.append({"types": list(img),
                                     "canon": rec["canon"]})
                break
    achievers[str(key)] = {"orbits": len(orb), "examples": examples}

# Tommy's orbit in the census, and its own-rows point(s)
BY_COLS = {}
for i, t in enumerate(STEP_TYPES):
    BY_COLS[tuple(sorted([t["full"][0], t["full"][1]]))] = i


def type_index_of_step(step):
    mask, w1, w2 = step
    c1 = pattern_columns(mask, w1)[0]
    c2 = pattern_columns(mask, w2)[0]
    return BY_COLS[tuple(sorted([c1, c2]))]


tommy_types = tuple(type_index_of_step(s) for s in TOMMY_STEPS)
tommy_rec = None
for rec in records:
    if tommy_types in sym_images_types(rec["types"]):
        tommy_rec = rec
        break
assert tommy_rec is not None, "Tommy orbit not found in census"
print(f"Tommy orbit: own_weight={tommy_rec['own_weight']} "
      f"pins={tommy_rec['pins']} pinky_variants="
      f"{tommy_rec['pinky_variants']} canon={tommy_rec['canon']}",
      flush=True)

# ------------------------------------------------- within-step simultaneity
def apply_turn(dstate, Tf, t, amt):
    return {L: (dstate[L] + Tf[L][t] * amt) % MOD for L in LETTERS}


def simultaneity_test(steps, n_trials=300, seed=20261122):
    """Copied from per_weight_optima.py: at each step, neither turn's
    amount (memo: S row of the initial state; clean: step-start
    witness) may change when the partner turn is applied first.
    Plus the exact symbolic Tf condition for clean turns."""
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
    """Own-rows full check: basis = the scheme's own 5 memo S rows;
    verify_basis 1000 + within-step simultaneity test."""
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


# refs under own-rows, fully checked
refs = {}
for tag, steps in (("tommy_simul", TOMMY_STEPS),
                   ("swapped_bowen", SWAPPED)):
    chk = full_check_steps([tuple(s) for s in steps])
    chk["calibration"] = cal[tag]
    refs[tag] = chk
    print(f"ref {tag}: point=({chk['own_weight']},{chk['pins']},"
          f"{chk['pinky']}) verify={chk['verify_basis_own_rows']['passed']}"
          f"/1000 sim={chk['simultaneity']['all_pass']}", flush=True)

# ------------------------------------------------------------ per weight
weights_out = {}
for ow in sorted(own_orbit_dist):
    pts_w = sorted({(p, pk) for (w2, p, pk) in all_keys if w2 == ow})
    par_w = sorted((p, pk) for (p, pk) in pts_w
                   if not any((q, qk) != (p, pk) and q <= p and qk <= pk
                              and (q < p or qk < pk) for (q, qk) in pts_w))
    ordered_par = sorted(par_w, key=lambda q: (q[0] + q[1], q[0], q[1]))
    chosen, tried, used_point = None, [], None
    for pt in ordered_par:
        cands = sorted(pool[(ow, pt[0], pt[1])].values())
        for ci, types in enumerate(cands):
            if ci >= 16:
                break
            res = full_check_steps(steps_of(types))
            tried.append({"point": [ow, pt[0], pt[1]],
                          "types": list(types),
                          "verify_passed":
                              res["verify_basis_own_rows"]["passed"],
                          "simultaneity_all_pass":
                              res["simultaneity"]["all_pass"],
                          "pass": res["pass"]})
            print(f"ow={ow} point={pt}: verify "
                  f"{res['verify_basis_own_rows']['passed']}/1000 "
                  f"sim={res['simultaneity']['all_pass']} "
                  f"pass={res['pass']} [{time.time()-t00:.0f}s]",
                  flush=True)
            if res["pass"]:
                chosen, used_point = res, pt
                break
        if chosen is not None:
            break
    weights_out[str(ow)] = {
        "orbits": own_orbit_dist[ow],
        "concrete": own_concrete_dist[ow],
        "pareto_points_in_weight": [[ow, p, pk] for (p, pk) in par_w],
        "representative_point": ([ow, used_point[0], used_point[1]]
                                 if used_point else None),
        "representative_is_pareto_in_weight": used_point in par_w,
        "candidates_tried": tried,
        "representative": chosen,
    }

out = {
    "calibre": "own-rows: own_weight = sum of nonzero coefficients of "
               "the scheme's own 5 memo S rows; every memo turn is "
               "directly one stored value (no combos of other memos)",
    "calibration": cal,
    "census": {"orbits": len(records), "concrete": total_concrete,
               "validated_against": "weight_proof_enum.json"},
    "own_weight_distribution": {
        "orbits": {str(k): v for k, v in sorted(own_orbit_dist.items())},
        "concrete": {str(k): v
                     for k, v in sorted(own_concrete_dist.items())}},
    "min_own_weight": min_own,
    "points": {str(k): v for k, v in sorted(points.items())},
    "frontier3d": [list(k) for k in frontier3d],
    "frontier3d_rep_only": [list(k) for k in frontier3d_rep],
    "frontier_achievers": achievers,
    "tommy_orbit": {"own_weight": tommy_rec["own_weight"],
                    "pins": tommy_rec["pins"],
                    "pinky_variants": tommy_rec["pinky_variants"],
                    "canon": tommy_rec["canon"],
                    "types": tommy_rec["types"]},
    "refs": refs,
    "weights": weights_out,
}
with open("ownrows_pareto.json", "w") as f:
    json.dump(out, f, indent=1)
print(f"JSON written [{time.time()-t00:.0f}s]", flush=True)
print("frontier3d:", frontier3d)
print("min_own_weight:", min_own)
for ow in sorted(own_orbit_dist):
    e = weights_out[str(ow)]
    r = e["representative"]
    print(f"ow={ow}: pareto_in_weight={e['pareto_points_in_weight']} "
          f"rep={e['representative_point']} "
          f"dist={r['own_dist'] if r else None} "
          f"verify={r['verify_basis_own_rows']['passed'] if r else None}")
print("DONE")
