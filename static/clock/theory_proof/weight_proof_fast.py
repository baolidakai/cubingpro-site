"""Fast validity checker for the weight proof: suffix-criterion
cleanness + mod-2/mod-3 column independence. No matrix inverse unless
a scheme is valid (module extraction is separate).

Conventions: step types from weight_proof_lib.STEP_TYPES; each type has
  full  = (colA, colB): two 14-vectors over COORDS, signed in {-1,0,1}
  front = (fA, fB): two 9-vectors over FRONT9, signed.
A scheme = list of 7 step types (index 0 = step 1 ... 6 = step 7).
Turn 2s uses front[0]/full[0], turn 2s+1 uses front[1]/full[1].
"""
import sys
sys.path.insert(0, '.')
from weight_proof_lib import STEP_TYPES

# ------------------------------------------------------------ F2 basis
def f2_insert(basis, vec):
    """basis: dict pivot->int mask (14-bit, bit r = coord r value mod 2).
    vec: 14-bit mask. Returns new basis dict or None if dependent."""
    v = vec
    b = dict(basis)
    while v:
        p = v.bit_length() - 1
        if p in b:
            v ^= b[p]
        else:
            b[p] = v
            return b
    return None


def col_mask2(col):
    m = 0
    for r, v in enumerate(col):
        if v % 2:
            m |= 1 << r
    return m


# ------------------------------------------------------------ F3 basis
def f3_insert(basis, vec):
    """basis: dict pivot->tuple(14) over F3 (leading pivot coeff 1).
    vec: tuple(14) over Z (signed). Returns new basis or None."""
    v = [x % 3 for x in vec]
    b = dict(basis)
    for p in range(13, -1, -1):
        if v[p] == 0:
            continue
        if p in b:
            f = v[p]  # pivot coeff of basis row is 1
            row = b[p]
            v = [(x - f * y) % 3 for x, y in zip(v, row)]
        else:
            inv = pow(v[p], -1, 3)
            b[p] = tuple((x * inv) % 3 for x in v)
            return b
    return None if all(x == 0 for x in v) else b


# ------------------------------------------------------- scheme checking
def sigs_step_check(sigs, fA, fB):
    """sigs: tuple of 9 bytes objects = each front dial's values on the
    already-fixed suffix columns (encoded value+1), in turn order.
    fA, fB: the step's two front columns (signed 9-tuples); turn A uses
    fA with partner fB, turn B vice versa.
    Returns (cleanA, cleanB, new_sigs)."""
    groups = {}
    for a in range(9):
        groups.setdefault(sigs[a], []).append(a)
    zero_sig = bytes([1] * (len(sigs[0]) if sigs else 0))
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

    cleanA = turn_clean(fA, fB)
    cleanB = turn_clean(fB, fA)
    new_sigs = tuple(
        bytes((fA[a] + 1, fB[a] + 1)) + sigs[a] for a in range(9))
    return cleanA, cleanB, new_sigs


def check_scheme_types(types):
    """Full fast validity check of a scheme (list of 7 step types).
    Returns (valid, nonclean_count, clean_set)."""
    sigs = tuple(b"" for _ in range(9))
    b2, b3 = {}, {}
    nonclean = 0
    clean = set()
    for s in range(6, -1, -1):
        t = types[s]
        for col in t["full"]:
            b2n = f2_insert(b2, col_mask2(col))
            if b2n is None:
                return False, None, None
            b2 = b2n
            b3n = f3_insert(b3, col)
            if b3n is None:
                return False, None, None
            b3 = b3n
        cA, cB, sigs = sigs_step_check(sigs, t["front"][0], t["front"][1])
        if cA:
            clean.add(2 * s)
        else:
            nonclean += 1
        if cB:
            clean.add(2 * s + 1)
        else:
            nonclean += 1
    return (nonclean == 5), nonclean, clean


def types_to_steps(types):
    return [(t["mask"], t["wheels"][0], t["wheels"][1]) for t in types]
