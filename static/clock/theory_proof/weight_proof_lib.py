"""Shared library for the weight-18 global-minimum proof effort (2026-11-21).

Core objects:
- STEP_TYPES: all (mask, {w1,w2}) with w1 != w2 corners, deduped by their
  op-column pair. For each: full 14-coord columns (signed -1/0/1) and
  front 9-dial columns.
- clean_criterion(steps): cleanness of all 14 turns via the SUFFIX
  criterion (derived from the step-start form identity):
    turn i in step s is clean iff
      EYE:   some front dial a: F[a][i] = +-1 and F[a][k] = 0
             for all k in [2s, 14), k != i; or
      MATCH: some front a != b: F[a][i]-F[b][i] = +-1 and
             F[a][k] == F[b][k] for all k in [2s, 14), k != i,
  where F = front rows of Tfull (values mod 12 in {0,1,11}).
  (Validated against clean_map in weight_proof_phase0.py.)
- module key machinery: span fingerprint of the residual module via
  md5 of the sorted unique element array (CRT-free, exact).
"""
import sys, itertools, hashlib
sys.path.insert(0, '.')
import numpy as np
from clock_model import *
from matrix import *
from noflip_lib import *
from op_rule import op_pattern

CORNERS4 = ["TL", "TR", "BL", "BR"]
FRONT9 = ["UL", "U", "UR", "L", "C", "R", "DL", "D", "DR"]


def pattern_columns(mask, wheel):
    """(full 14-vector over COORDS, front 9-vector) of signed values
    in {-1,0,1} for op_pattern(mask, wheel)."""
    plus, minus = op_pattern(mask, wheel)
    full = []
    for c in COORDS:
        full.append(1 if c in plus else (-1 if c in minus else 0))
    front = []
    for a in FRONT9:
        front.append(1 if a in plus else (-1 if a in minus else 0))
    return tuple(full), tuple(front)


def build_step_types():
    """All (mask, unordered wheel pair) step types, deduped by the
    unordered pair of full columns. Returns list of dicts."""
    seen = {}
    types = []
    for mask in itertools.product((0, 1), repeat=4):
        for w1, w2 in itertools.combinations(CORNERS4, 2):
            c1 = pattern_columns(mask, w1)
            c2 = pattern_columns(mask, w2)
            key = tuple(sorted([c1[0], c2[0]]))
            if key in seen:
                continue
            seen[key] = True
            types.append({
                "mask": mask, "wheels": (w1, w2),
                "full": (c1[0], c2[0]),      # two 14-vectors (signed)
                "front": (c1[1], c2[1]),     # two 9-vectors (signed)
            })
    return types


STEP_TYPES = build_step_types()


def steps_from_types(type_list):
    """Convert a list of 7 step-type dicts to framework steps
    [(mask, w1, w2), ...] (wheel order as stored)."""
    return [(t["mask"], t["wheels"][0], t["wheels"][1]) for t in type_list]


def front_matrix(steps):
    """9 x 14 front matrix (mod-12 values 0/1/11) from framework steps."""
    Tf = patterns_to_Tfull(method_patterns(7, steps))
    return [[Tf[a][k] for k in range(14)] for a in FRONT9]


def clean_criterion_front(F):
    """F: 9x14 front matrix (mod-12 values). Returns set of clean turns
    via the suffix criterion."""
    clean = set()
    for i in range(14):
        s2 = (i // 2) * 2
        ok = False
        for a in range(9):
            if F[a][i] in (1, 11) and all(
                    F[a][k] == 0 for k in range(s2, 14) if k != i):
                ok = True
                break
        if not ok:
            for a, b in itertools.combinations(range(9), 2):
                d = (F[a][i] - F[b][i]) % 12
                if d in (1, 11) and all(
                        F[a][k] == F[b][k]
                        for k in range(s2, 14) if k != i):
                    ok = True
                    break
        if ok:
            clean.add(i)
    return clean


def clean_criterion(steps):
    return clean_criterion_front(front_matrix(steps))


# ------------------------------------------------------------- module keys
def span_fingerprint(rows):
    """Exact fingerprint of span(rows) over Z_12: md5 of the sorted
    unique element array + element count + weight histogram."""
    R = np.array(rows, dtype=np.int64) % 12
    grids = np.indices((12,) * R.shape[0], dtype=np.int64)
    grids = grids.reshape(R.shape[0], -1).T
    V = (grids @ R) % 12
    U = np.unique(V, axis=0)
    w = (U != 0).sum(axis=1)
    hist = np.bincount(w, minlength=15)
    h = hashlib.md5(U.tobytes()).hexdigest()
    return {"md5": h, "size": int(len(U)),
            "weight_hist": [int(x) for x in hist],
            "min_elem_weight": int(w[w > 0].min()) if (w > 0).any() else 0}


def rows_key(rows):
    """Cheap leaf key: sorted tuple of the generating S rows."""
    return tuple(sorted(tuple(int(v) % 12 for v in r) for r in rows))
