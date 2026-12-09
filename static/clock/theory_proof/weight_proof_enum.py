"""Phase 2: exhaustive backward enumeration of all valid
fully-simultaneous 5-memo no-flip schemes, up to the verified V4
symmetry group (rot180, mirror_lr, mirror_tb act on step 7).

DFS from step 7 down to step 1, with:
- suffix-criterion cleanness evaluated incrementally (signatures),
- nonclean budget pruning (exactly 5 total),
- dead-live-set pruning (no live pair/eye => all remaining turns
  forced nonclean),
- mod-2 / mod-3 column-independence pruning (necessary for T
  invertible),
- step 7 restricted to V4-canonical step types (every scheme's V4
  orbit has a representative with canonical step 7; the residual
  module's min basis weight is V4-invariant).

Sharded by (step7 type, step6 type); progress in
weight_proof_enum.json, resumable. At each valid leaf: recompute S
via the anchored fast inverse, assert min_generators == 5, record
the S-row-set (key1) census with an example.
"""
import sys, os, json, time, itertools
sys.path.insert(0, '.')
from clock_model import *
from matrix import *
from noflip_lib import *
from weight_lib import steps_T_S_fast
from weight_proof_lib import STEP_TYPES, rows_key, pattern_columns
from weight_proof_fast import col_mask2, f2_insert, f3_insert

PROG = "weight_proof_enum.json"
NT = len(STEP_TYPES)
POS2L = {v: k for k, v in LETTER_POS.items()}
CORNERS4 = ["TL", "TR", "BL", "BR"]
CIDX = {"TL": 0, "TR": 1, "BL": 2, "BR": 3}


# ------------------------------------------------------------- V4 action
def letter_perm(fn):
    return {L: POS2L[fn(*LETTER_POS[L])] for L in LETTERS}


SYMS = {
    "id": letter_perm(lambda f, y, x: (f, y, x)),
    "rot180": letter_perm(lambda f, y, x: (f, 2 - y, 2 - x)),
    "mirror_lr": letter_perm(lambda f, y, x: (f, y, 2 - x)),
    "mirror_tb": letter_perm(lambda f, y, x: (f, 2 - y, x)),
}


def corner_perm_of(lp):
    m = {"UL": "TL", "UR": "TR", "DL": "BL", "DR": "BR"}
    return {c: m[lp[d]] for d, c in m.items()}


def build_sym_action():
    """type index -> type index under each symmetry."""
    by_cols = {}
    for i, t in enumerate(STEP_TYPES):
        by_cols[tuple(sorted([t["full"][0], t["full"][1]]))] = i
    action = {}
    for name, lp in SYMS.items():
        cp = corner_perm_of(lp)
        mp = {}
        for i, t in enumerate(STEP_TYPES):
            mask = [0] * 4
            for c in CORNERS4:
                mask[CIDX[cp[c]]] = t["mask"][CIDX[c]]
            cols = []
            for w in t["wheels"]:
                cols.append(pattern_columns(tuple(mask), cp[w])[0])
            mp[i] = by_cols[tuple(sorted(cols))]
        action[name] = mp
    return action


ALLOWED = list(range(NT))  # candidate types per step (validation may restrict)

SYM_ACTION = build_sym_action()
# canonical step-7 types: orbit minima under the group
_orbit_min = {}
for i in range(NT):
    orb = {SYM_ACTION[g][i] for g in SYMS}
    _orbit_min[i] = min(orb)
CANON7 = sorted({v for v in _orbit_min.values()})
print(f"V4 action built; step-7 canonical types: {len(CANON7)} of {NT}",
      flush=True)

# per-type precomputed data
TP = []
for t in STEP_TYPES:
    TP.append({
        "front": t["front"],
        "cols2": [col_mask2(c) for c in t["full"]],
        "cols3": [tuple(v % 3 for v in c) for c in t["full"]],
    })


# ------------------------------------------------------------- DFS core
class Enum:
    def __init__(self):
        self.nodes = [0] * 8
        self.leaves = 0
        self.valid = 0
        self.key1 = {}
        self.mingens_bad = 0
        self.dead_prunes = 0
        self.budget_prunes = 0
        self.indep_prunes = 0

    def dfs(self, s, sigs, b2, b3, nonclean, chosen):
        """Choose step s (steps s+1..6 already in `chosen`, which is a
        list of type indices for steps 0..6 built from the end)."""
        self.nodes[s + 1] += 1
        if s < 0:
            self.leaf(chosen, nonclean)
            return
        for ti in range(NT):
            tp = TP[ti]
            # independence of the two new columns
            nb2 = b2
            ok = True
            for cm in tp["cols2"]:
                nb2 = f2_insert(nb2, cm)
                if nb2 is None:
                    ok = False
                    break
            if not ok:
                self.indep_prunes += 1
                continue
            nb3 = b3
            for cv in tp["cols3"]:
                nb3 = f3_insert(nb3, cv)
                if nb3 is None:
                    ok = False
                    break
            if not ok:
                self.indep_prunes += 1
                continue
            fA, fB = tp["front"]
            cA, cB, nsigs = self.step_check(sigs, fA, fB)
            nn = nonclean + (not cA) + (not cB)
            if nn > 5 or nn + 2 * s < 5:
                self.budget_prunes += 1
                continue
            if s > 0:
                # dead live-set? groups all singleton and no zero dial
                if self.dead(nsigs):
                    if nn + 2 * s != 5:
                        self.dead_prunes += 1
                        continue
            chosen.append(ti)
            self.dfs(s - 1, nsigs, nb2, nb3, nn, chosen)
            chosen.pop()

    @staticmethod
    def dead(sigs):
        seen = set()
        has_pair = False
        zero = bytes([1] * len(sigs[0]))
        has_zero = False
        for sg in sigs:
            if sg == zero:
                has_zero = True
            if sg in seen:
                has_pair = True
            seen.add(sg)
        return not (has_pair or has_zero)

    @staticmethod
    def step_check(sigs, fA, fB):
        groups = {}
        for a in range(9):
            groups.setdefault(sigs[a], []).append(a)
        zero_sig = bytes([1] * len(sigs[0]))
        zero_dials = groups.get(zero_sig, [])

        def turn_clean(fX, fP):
            for a in zero_dials:
                if fP[a] == 0 and fX[a] in (1, -1):
                    return True
            for g in groups.values():
                if len(g) < 2:
                    continue
                for ii in range(len(g)):
                    for jj in range(ii + 1, len(g)):
                        a, b = g[ii], g[jj]
                        if fP[a] == fP[b] and (fX[a] - fX[b]) in (1, -1):
                            return True
            return False

        cA = turn_clean(fA, fB)
        cB = turn_clean(fB, fA)
        nsigs = tuple(bytes((fA[a] + 1, fB[a] + 1)) + sigs[a]
                      for a in range(9))
        return cA, cB, nsigs

    def leaf(self, chosen, nonclean):
        self.leaves += 1
        assert nonclean == 5
        types = [STEP_TYPES[i] for i in chosen]
        steps = [(t["mask"], t["wheels"][0], t["wheels"][1])
                 for t in types]
        r = steps_T_S_fast(steps)
        assert r is not None, "leaf T not invertible despite pruning"
        Tf, T, S = r
        # recompute clean set via signatures from scratch (cheap assert
        # path: use fast checker)
        from weight_proof_fast import check_scheme_types
        ok, nc, clean = check_scheme_types(types)
        assert ok and nc == 5
        rows = [S[i] for i in range(14) if i not in clean]
        if min_generators(rows) != 5:
            self.mingens_bad += 1
            return
        self.valid += 1
        k1 = rows_key(rows)
        ent = self.key1.setdefault(json.dumps(k1),
                                   {"count": 0, "example": list(chosen)})
        ent["count"] += 1


def load_state():
    if os.path.exists(PROG):
        return json.load(open(PROG))
    return {"shards_done": [], "nodes": [0] * 8, "leaves": 0, "valid": 0,
            "key1": {}, "mingens_bad": 0, "dead_prunes": 0,
            "budget_prunes": 0, "indep_prunes": 0, "started": time.time(),
            "elapsed": 0.0}


def save_state(st):
    tmp = PROG + ".tmp"
    with open(tmp, "w") as f:
        json.dump(st, f)
    os.replace(tmp, PROG)


def run_shard(st, t7, t6):
    """DFS with steps 7,6 fixed to types t7,t6 (0-based steps 6,5)."""
    en = Enum()
    en.key1 = st["key1"]
    sigs = tuple(b"" for _ in range(9))
    b2, b3 = {}, {}
    nonclean = 0
    chosen = [None] * 7
    ok_all = True
    for s, ti in ((6, t7), (5, t6)):
        tp = TP[ti]
        for cm in tp["cols2"]:
            b2 = f2_insert(b2, cm)
            if b2 is None:
                ok_all = False
                break
        if ok_all:
            for cv in tp["cols3"]:
                b3 = f3_insert(b3, cv)
                if b3 is None:
                    ok_all = False
                    break
        if not ok_all:
            return en
        cA, cB, sigs = Enum.step_check(sigs, tp["front"][0],
                                       tp["front"][1])
        nonclean += (not cA) + (not cB)
        chosen[s] = ti
    if nonclean > 5 or nonclean + 2 * 5 < 5:
        return en
    if Enum.dead(sigs):
        # all 10 remaining turns forced nonclean: total >= 10 > 5
        return en
    # fill chosen list in step order for the recursive core: the core
    # appends from the end; emulate by passing a list and index base.
    core_chosen = [chosen[6], chosen[5]]
    en.dfs_shard(4, sigs, b2, b3, nonclean, core_chosen, chosen)
    return en


# monkey-patch a shard-aware dfs that maintains full chosen-by-step
def dfs_shard(self, s, sigs, b2, b3, nonclean, core_chosen, chosen):
    self.nodes[s + 1] += 1
    if s >= 0 and Enum.dead(sigs) and nonclean + 2 * (s + 1) != 5:
        self.dead_prunes += 1
        return
    if s < 0:
        self.leaf([chosen[i] for i in range(7)], nonclean)
        return
    for ti in ALLOWED:
        tp = TP[ti]
        nb2 = b2
        ok = True
        for cm in tp["cols2"]:
            nb2 = f2_insert(nb2, cm)
            if nb2 is None:
                ok = False
                break
        if not ok:
            self.indep_prunes += 1
            continue
        nb3 = b3
        for cv in tp["cols3"]:
            nb3 = f3_insert(nb3, cv)
            if nb3 is None:
                ok = False
                break
        if not ok:
            self.indep_prunes += 1
            continue
        fA, fB = tp["front"]
        cA, cB, nsigs = Enum.step_check(sigs, fA, fB)
        nn = nonclean + (not cA) + (not cB)
        if nn > 5 or nn + 2 * s < 5:
            self.budget_prunes += 1
            continue
        if s > 0 and Enum.dead(nsigs) and nn + 2 * s != 5:
            self.dead_prunes += 1
            continue
        chosen[s] = ti
        self.dfs_shard(s - 1, nsigs, nb2, nb3, nn, core_chosen, chosen)
        chosen[s] = None


Enum.dfs_shard = dfs_shard


def main():
    st = load_state()
    shards = [(t7, t6) for t7 in CANON7 for t6 in range(NT)]
    done = set(tuple(x) for x in st["shards_done"])
    print(f"total shards {len(shards)}, already done {len(done)}",
          flush=True)
    t_start = time.time()
    for (t7, t6) in shards:
        if (t7, t6) in done:
            continue
        t0 = time.time()
        en = run_shard(st, t7, t6)
        st["shards_done"].append([t7, t6])
        for i in range(8):
            st["nodes"][i] += en.nodes[i]
        st["leaves"] += en.leaves
        st["valid"] += en.valid
        st["mingens_bad"] += en.mingens_bad
        st["dead_prunes"] += en.dead_prunes
        st["budget_prunes"] += en.budget_prunes
        st["indep_prunes"] += en.indep_prunes
        st["elapsed"] += time.time() - t0
        save_state(st)
        print(f"shard ({t7},{t6}) done {time.time()-t0:.0f}s; "
              f"total valid={st['valid']} leaves={st['leaves']} "
              f"key1={len(st['key1'])} shards={len(st['shards_done'])}"
              f"/{len(shards)}", flush=True)
    print(f"ENUMERATION COMPLETE: valid={st['valid']} "
          f"leaves={st['leaves']} distinct key1={len(st['key1'])} "
          f"nodes={st['nodes']}", flush=True)


if __name__ == "__main__":
    main()
