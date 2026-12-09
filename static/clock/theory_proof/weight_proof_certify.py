"""Span census of the Phase-2 enumeration + per-span min-basis
certification.

- Group the 156 enumerated row-sets by literal span, then by span
  up to V4 coordinate permutation (canonical span).
- For each canonical span: verify min element weight, prove no basis
  of weight <= 17 (basis_search target=18, wmax chosen airtight),
  then find the exact optimum by increasing targets.
Checkpointed to weight_proof_certify.json.
"""
import sys, os, json, time, hashlib, itertools
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from noflip_lib import *
from weight_lib import basis_search, span_sets
from weight_proof_lib import span_fingerprint
import weight_proof_enum as we

OUT = "weight_proof_certify.json"

# V4 coordinate permutations on COORDS indices
POS2L = {v: k for k, v in LETTER_POS.items()}
COORD_IDX = {L: i for i, L in enumerate(COORDS)}
CPERMS = {}
for name, lp in we.SYMS.items():
    perm = [0] * 14
    for L, i in COORD_IDX.items():
        perm[COORD_IDX[lp[L]]] = i   # new[j] = old[perm[j]]
    CPERMS[name] = perm


def span_elements(rows):
    import numpy as np
    R = np.array(rows, dtype=np.int64) % 12
    grids = np.indices((12,) * R.shape[0], dtype=np.int64)
    grids = grids.reshape(R.shape[0], -1).T
    V = (grids @ R) % 12
    return np.unique(V, axis=0)


def canonical_span(rows):
    """(canonical md5, min elem weight) of span(rows) over V4
    coordinate permutations."""
    import numpy as np
    U = span_elements(rows)
    minw = int((U != 0).sum(axis=1).min())
    best = None
    for name, perm in CPERMS.items():
        img = np.unique(U[:, perm], axis=0)
        m = hashlib.md5(img.tobytes()).hexdigest()[:12]
        if best is None or m < best:
            best = m
    return best, minw


def main():
    dfs = json.load(open("weight_proof_enum.json"))
    key1 = dfs["key1"]
    print(f"{len(key1)} enumerated row-sets", flush=True)
    # reuse a previous grouping if the census is unchanged
    if os.path.exists(OUT):
        prev = json.load(open(OUT))
        if prev.get("n_rowsets") == len(key1) and prev.get("canon"):
            canon = {cm: {"literal_spans": e["literal_spans"],
                          "rowsets": e["rowsets"],
                          "schemes": e["schemes"],
                          "min_elem_weight": e["min_elem_weight"],
                          "rows": e["rows"]}
                     for cm, e in prev["canon"].items()}
            print(f"reusing grouping: {len(canon)} canonical spans",
                  flush=True)
            state = prev
            _certify(canon, state)
            return
    # literal span grouping
    lit = {}
    for k1s, ent in key1.items():
        rows = [tuple(x) for x in json.loads(k1s)]
        fp = span_fingerprint([list(r) for r in rows])
        lit.setdefault(fp["md5"], []).append((k1s, rows))
    print(f"literal spans: {len(lit)}", flush=True)
    # canonical grouping
    canon = {}
    for md5, lst in lit.items():
        rows = lst[0][1]
        cm, minw = canonical_span(rows)
        ent = canon.setdefault(cm, {"literal_spans": [], "rowsets": 0,
                                    "schemes": 0, "min_elem_weight": minw,
                                    "rows": [list(r) for r in rows]})
        ent["literal_spans"].append(md5)
        ent["rowsets"] += len(lst)
        ent["schemes"] += sum(key1[k1s]["count"] for k1s, _ in lst)
        ent["min_elem_weight"] = min(ent["min_elem_weight"], minw)
    print(f"canonical spans (up to V4): {len(canon)}", flush=True)

    state = {"canon": {}}
    if os.path.exists(OUT):
        state = json.load(open(OUT))
    state["n_rowsets"] = len(key1)
    state["n_literal_spans"] = len(lit)
    state["n_canonical_spans"] = len(canon)
    for cm, ent in canon.items():
        prev = state["canon"].get(cm, {})
        state["canon"][cm] = {**ent, **prev,
                              "literal_spans": ent["literal_spans"],
                              "rowsets": ent["rowsets"],
                              "schemes": ent["schemes"],
                              "min_elem_weight": ent["min_elem_weight"]}
    with open(OUT, "w") as f:
        json.dump(state, f)

    _certify(canon, state)


def _certify(canon, state):
    for cm, ent in sorted(canon.items()):
        rec = state["canon"][cm]
        if rec.get("certified"):
            print(f"span {cm}: already certified opt="
                  f"{rec.get('optimum')}", flush=True)
            continue
        rows = ent["rows"]
        m = ent["min_elem_weight"]
        t0 = time.time()
        # prove no basis <= 17: any such basis has all elements of
        # weight <= 17 - 4m (the other four are >= m each), so a pool
        # of elements up to weight 18 - 4m is airtight.
        bw, basis, st = basis_search(rows, target=18, wmax=18 - 4 * m,
                                     node_cap=200_000_000)
        assert bw is None and not st["capped"], \
            f"span {cm}: beat-18 search unexpected {bw} {st}"
        # find optimum
        opt = None
        for T in range(19, 34):
            wmax = max(10, T - 4 * m)
            bw, basis, st = basis_search(rows, target=T, wmax=wmax,
                                         node_cap=200_000_000)
            assert not st["capped"], f"span {cm} T={T} capped"
            if bw is not None:
                opt = bw
                rec["optimum_basis"] = basis
                break
        assert opt is not None, f"span {cm}: no basis found up to 32"
        rec["optimum"] = opt
        rec["certified"] = True
        rec["cert_seconds"] = round(time.time() - t0, 1)
        with open(OUT, "w") as f:
            json.dump(state, f)
        print(f"span {cm}: optimum {opt} "
              f"(rowsets {ent['rowsets']}, schemes {ent['schemes']}, "
              f"min_elem_w {m}) [{time.time()-t0:.0f}s]", flush=True)
    from collections import Counter
    dist = Counter(v["optimum"] for v in state["canon"].values())
    print(f"CERTIFICATION COMPLETE: {len(canon)} canonical spans, "
          f"optimum distribution {dict(dist)}", flush=True)


if __name__ == "__main__":
    main()
