"""Linear algebra over Z_12 + the coordinate conversion machinery.

Key objects:
- W: 18x14 matrix, dial_value = W . scr (mod 12), rows indexed by LETTERS.
- M: 14x14 coord rows of W (coords = M . scr). det(M) = -14641, a unit mod 12.
- Minv: M^{-1} mod 12. dial_coord_row(L) = W[L] . Minv  (14-vector over coords).
- T_full: 18x14 op-effect matrix for a method (probe ops on solved clock).
- T: 14x14 restriction of T_full to COORDS rows. x = -T^{-1} . s_coords.
- S = -T^{-1} mod 12: rows are the memo linear forms over coords.
"""
import sys
sys.path.insert(0, '.')
from clock_model import *
import math

# ------------------------------------------------------------------ mod-12 linalg
def mat_vec_mod(A, v, m=MOD):
    return [sum(A[i][j] * v[j] for j in range(len(v))) % m for i in range(len(A))]


def mat_mat_mod(A, B, m=MOD):
    n, k, p = len(A), len(B), len(B[0])
    return [[sum(A[i][t] * B[t][j] for t in range(k)) % m
             for j in range(p)] for i in range(n)]


def det_int(A):
    n = len(A)
    A = [row[:] for row in A]
    sign = 1
    prev = 1
    for k in range(n - 1):
        if A[k][k] == 0:
            piv = next((r for r in range(k + 1, n) if A[r][k] != 0), None)
            if piv is None:
                return 0
            A[k], A[piv] = A[piv], A[k]
            sign = -sign
        for i in range(k + 1, n):
            for j in range(k + 1, n):
                A[i][j] = (A[i][j] * A[k][k] - A[i][k] * A[k][j]) // prev
        prev = A[k][k]
        for i in range(k + 1, n):
            A[i][k] = 0
    return sign * A[n - 1][n - 1]


def adjugate(A):
    n = len(A)
    adj = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            minor = [[A[r][c] for c in range(n) if c != j]
                     for r in range(n) if r != i]
            adj[j][i] = ((-1) ** (i + j)) * det_int(minor)
    return adj


def inv_mod(A, m=MOD):
    """Inverse mod m; requires det(A) a unit mod m. Returns None otherwise."""
    d = det_int(A)
    if math.gcd(d % m, m) != 1:
        return None
    dinv = pow(d % m, -1, m)
    adj = adjugate(A)
    n = len(A)
    return [[(dinv * adj[i][j]) % m for j in range(n)] for i in range(n)]


def rank_mod_prime(A, p):
    """Rank of integer matrix over F_p."""
    A = [[a % p for a in row] for row in A]
    nrows, ncols = len(A), len(A[0])
    r = 0
    for c in range(ncols):
        piv = next((i for i in range(r, nrows) if A[i][c] % p != 0), None)
        if piv is None:
            continue
        A[r], A[piv] = A[piv], A[r]
        inv = pow(A[r][c], -1, p)
        A[r] = [(v * inv) % p for v in A[r]]
        for i in range(nrows):
            if i != r and A[i][c] % p != 0:
                f = A[i][c]
                A[i] = [(a - f * b) % p for a, b in zip(A[i], A[r])]
        r += 1
        if r == nrows:
            break
    return r


def min_generators(rows):
    """Min number of Z_12-generators of the submodule spanned by `rows`
    (list of vectors over Z_12). = max(rank mod 3, rank mod 2) by CRT +
    Nakayama (Z_12 = Z_3 x Z_4; Z_4 local with residue field F_2)."""
    if not rows:
        return 0
    return max(rank_mod_prime(rows, 3), rank_mod_prime(rows, 2))


# ------------------------------------------------------------------ W, M
def build_W():
    """W[letter][j] = dial value after unit scramble e_j."""
    W = {L: [0] * 14 for L in LETTERS}
    for j in range(14):
        scr = [0] * 14
        scr[j] = 1
        d = dials(scramble_state(scr))
        for L in LETTERS:
            W[L][j] = d[L] % MOD
    return W


W = build_W()
M = [[W[c][j] for j in range(14)] for c in COORDS]
MINV = inv_mod(M)
assert MINV is not None, "coord map not invertible mod 12"


def dial_coord_row(letter):
    """Coefficient 14-vector over COORDS for one dial letter."""
    w = W[letter]
    return [sum(w[j] * MINV[j][i] for j in range(14)) % MOD for i in range(14)]


DIAL_ROW = {L: dial_coord_row(L) for L in LETTERS}


def formula_coord_row(formula):
    """Memo formula string -> 14-vector over COORDS."""
    f = parse_formula(formula)
    row = [0] * 14
    for L, c in f.items():
        for i in range(14):
            row[i] = (row[i] + c * DIAL_ROW[L][i]) % MOD
    return row


def row_to_formula(row):
    """Best-effort: express a coord row back in dial letters (for display).
    Uses the fact that coord rows are themselves dial values: try to write
    the row as a signed sum of distinct dial letters (coeffs +-1)."""
    # Search: the row as a linear form in coords; find letter subset with
    # matching values via the letter rows. Greedy exact cover over +-1.
    best = None
    import itertools
    letters = LETTERS
    # try subsets up to size 8 with signs: too big; instead solve via
    # expressing row in the *dial* basis: value = sum c_L * dial_L, and
    # dial_L = DIAL_ROW[L] . coords. We want c_L in {-1,0,1}.
    # This is a small integer least-squares; brute force over sign patterns
    # of the support is expensive, so use the dual: row . Minv... note
    # DIAL_ROW[L] = W[L] . MINV, so c . DIAL_ROW = (c . W) . MINV.
    # Let y = c . W (14-vector over scrambles); then row = y . MINV, i.e.
    # y = row . M. So y is determined! Then find c in {-1,0,1}^18 with c.W = y.
    y = [sum(row[i] * M[i][j] for i in range(14)) % MOD for j in range(14)]
    # Now solve c.W = y with c_L in {-1,0,1}: W is 18x14, rank 14.
    # Use the 14 coord rows (they form a basis): c restricted to coords
    # gives y directly... but we want a *sparse* representation.
    # Simple approach: try c supported on coords first (that IS the row
    # itself); then try replacing pairs using the back-corner relations.
    return None  # display handled by caller via explicit formulas


# ------------------------------------------------------------------ T matrices
def build_T_full(op_apply):
    """18x14: column i = dial changes from op i with angle +1 on solved clock."""
    T = {L: [0] * 14 for L in LETTERS}
    for i in range(14):
        ops = [0] * 14
        ops[i] = 1
        st = new_clocks()
        op_apply(st, ops)
        d = dials(st)
        for L in LETTERS:
            T[L][i] = d[L] % MOD
    return T


def T_from_full(Tfull):
    return [[Tfull[c][j] for j in range(14)] for c in COORDS]


def solve_with(T, s_coords):
    """x = -T^{-1} . s (mod 12); T is 14x14, must be invertible mod 12."""
    Ti = inv_mod(T)
    assert Ti is not None, "T not invertible mod 12"
    neg = [[(-v) % MOD for v in row] for row in Ti]
    return mat_vec_mod(neg, s_coords)


# Full 18-dial op-effect tables for the two known methods (built lazily).
def get_method_tables():
    out = {}
    for name, fn in [("7sf", apply_ops_7sf), ("tommy", apply_ops_tommy)]:
        Tf = build_T_full(fn)
        T = T_from_full(Tf)
        out[name] = {"Tfull": Tf, "T": T, "det": det_int(T),
                     "S": [[(-v) % MOD for v in row]
                           for row in inv_mod(T)]}
    return out
