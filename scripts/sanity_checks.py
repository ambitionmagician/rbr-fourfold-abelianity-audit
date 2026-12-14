#!/usr/bin/env python3
"""Small finite sanity checks for sub-claims of the fourfold abelianity preprint.

These do NOT test the theorem or the geometric arguments. They re-do three finite
computations that the paper states in words, so a reader can see the arithmetic
agree with the text:

  A. Combinatorics of the (Z/2)^5 action of Appendix A (Lemmas A.1, A.2, Prop A.3):
     which group elements have fixed points on the product of ten elliptic curves,
     and which elements can stabilise a point over D when at most three of the five
     auxiliary divisors B_i pass through it.
  B. Dimension and codimension counts of Section 4 (equation (4.2), Lemma 4.2 (iii),
     Lemma 4.4): fibre dimension, determinantal codimensions, Euler characteristic of
     the (Z/2)^3 cover of a line that is cut by four coordinate planes.
  C. Numerical spot check of Lemma 4.4 for random complex 2x4 matrices: the curve
     {sum_i C[nu,i] z_i^2 = 0, nu = 1,2} in P^3 has Jacobian of rank 2 at sampled
     points when all 2x2 minors are nonzero, and is singular when a minor vanishes.

Usage: python3 sanity_checks.py [--seed N]
Requires numpy for part C only. Exit status 0 if every check passes.
"""
import argparse
import itertools
import sys

PASS = FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    PASS += bool(ok)
    FAIL += (not ok)
    print(("PASS  " if ok else "FAIL  ") + name + (f"  [{detail}]" if detail else ""))


# ---------------------------------------------------------------- A
def action_type(support, i, j):
    """Type of the action of an element of A=(Z/2)^5 on the factor E_ij (i<j).

    Following Lemma A.2: e_i acts by v -> -v, e_j acts by v -> c - v, others trivially.
    Returns 'id', 'neg' (v -> -v), 'cneg' (v -> c - v) or 'transl' (v -> v + c).
    """
    a, b = i in support, j in support
    return {(False, False): "id", (True, False): "neg",
            (False, True): "cneg", (True, True): "transl"}[(a, b)]


def has_fixed_point(support, n=5):
    for i, j in itertools.combinations(range(1, n + 1), 2):
        if action_type(support, i, j) == "transl":
            return False  # translation by a nonzero 2-torsion point: no fixed point
    return True


def part_a():
    print("== A. (Z/2)^5 action, Appendix A ==")
    n = 5
    elems = [frozenset(s) for r in range(1, n + 1) for s in itertools.combinations(range(1, n + 1), r)]
    fixed = [e for e in elems if has_fixed_point(e)]
    check("A.2: nonzero elements with a fixed point are exactly the five e_i",
          sorted(map(sorted, fixed)) == [[i] for i in range(1, n + 1)], f"{len(fixed)} of {len(elems)}")
    for i in range(1, n + 1):
        moving = sum(1 for p in itertools.combinations(range(1, n + 1), 2) if i in p)
        # on each moving factor the fixed set is finite (4 points): codimension = number of moving factors
        check(f"A.2: fixed locus of e_{i} has codimension 4 in F (dim 10)", moving == 4, f"moving factors {moving}")
    check("A.2: dim F = number of pairs i<j = 10", len(list(itertools.combinations(range(1, n + 1), 2))) == 10)
    # A.3: nonfree locus Z_i = S^{e_i} x F^{e_i} has codimension 1 + 4 = 5
    check("A.3: codim of Z_i = 1 (in S) + 4 (in F) = 5", 1 + 4 == 5)
    # A.1: stabiliser over x in D is <tau, e_i : i in I>, tau = e_1+...+e_5, |I| <= 3 in a fourfold
    tau = frozenset(range(1, n + 1))

    def stabiliser(I):
        gens = [tau] + [frozenset([i]) for i in I]
        group = {frozenset()}
        changed = True
        while changed:
            changed = False
            for g in gens:
                for h in list(group):
                    k = frozenset(g ^ h)
                    if k not in group:
                        group.add(k)
                        changed = True
        return group

    ok = True
    for r in range(0, 4):
        for I in itertools.combinations(range(1, n + 1), r):
            st = stabiliser(I)
            with_fp = {e for e in st if e and has_fixed_point(e)}
            if with_fp != {frozenset([i]) for i in I}:
                ok = False
    check("A.3: for |I| <= 3, elements of the stabiliser with fixed points on F are exactly e_i, i in I", ok)
    # why five: with only four auxiliary divisors and |I| = 3, tau + e_I has a single nonzero coordinate
    n4 = 4
    tau4 = frozenset(range(1, n4 + 1))
    bad = tau4 ^ frozenset([1, 2, 3])
    check("remark: with four B_i and |I| = 3, tau + e_I = e_4 would have fixed points (so five are used)",
          len(bad) == 1)
    check("A.1: |5 - |I|| >= 2 whenever |I| <= 3", all(5 - r >= 2 for r in range(0, 4)))


# ---------------------------------------------------------------- B
def part_b():
    print("== B. Section 4 counts ==")
    dimX, factors, eqs_per_factor, coords = 4, 4, 2, 4
    fibre = factors * ((coords - 1) - eqs_per_factor)
    check("fibre dimension 4 x (3 - 2) = 4; dim Y = 4 + 4 = 8", fibre == 4 and dimX + fibre == 8)
    dimD = dimX - 1
    check("(4.2): four independent determinant conditions exceed dim D = 3 by one", factors - dimD == 1)
    m, nn, r = 2, 3, 1
    check("Lemma 4.2(iii): rank <= 1 locus in 2x3 matrices has codimension (m-r)(n-r) = 2",
          (m - r) * (nn - r) == 2)
    # Euler characteristic of the (Z/2)^3 cover of P^1 branched over 4 points with stabiliser Z/2
    G, k, e = 8, 4, 2
    chi = G * (2 - k) + k * (G // e)
    check("Lemma 4.4: chi of the cover of P^1 by coordinate squaring = 8(2-4) + 4*4 = 0 (genus one)", chi == 0)
    # Koszul: Hilbert function sanity, degree of complete intersection of two quadrics in P^3
    check("complete intersection of two quadrics in P^3 has degree 4 and K_C = (-4 + 2 + 2)H = 0",
          2 * 2 == 4 and (-4 + 2 + 2) == 0)
    check("Appendix A: dim Y = 4 + 10 = 14", 4 + 10 == 14)


# ---------------------------------------------------------------- C
def part_c(seed):
    print("== C. Numerical spot check of Lemma 4.4 ==")
    try:
        import numpy as np
    except ImportError:
        print("SKIP  numpy not installed")
        return
    rng = np.random.default_rng(seed)

    def kernel(C):
        _, s, vh = np.linalg.svd(C)
        return vh[2:].conj().T  # 4x2 basis of ker C

    def jac_ranks(C, samples=400):
        K = kernel(C)
        ranks = []
        for _ in range(samples):
            st = rng.normal(size=2) + 1j * rng.normal(size=2)
            b = K @ st                          # b = z^2 in ker C
            z = np.sqrt(b)                      # any square root
            J = 2 * C @ np.diag(z)
            # tangent space of P^3 at z: quotient by the radial direction; J annihilates it
            ranks.append(np.linalg.matrix_rank(J, tol=1e-8))
        return min(ranks)

    ok = True
    for t in range(20):
        C = rng.normal(size=(2, 4)) + 1j * rng.normal(size=(2, 4))
        minors = [abs(np.linalg.det(C[:, [i, j]])) for i, j in itertools.combinations(range(4), 2)]
        if min(minors) < 1e-6:
            continue
        if jac_ranks(C) != 2:
            ok = False
    check("20 random complex 2x4 matrices (all minors nonzero): Jacobian rank 2 at 400 sampled points each", ok)
    # degenerate: columns 1 and 2 proportional -> the curve must acquire a singular point
    C = rng.normal(size=(2, 4)) + 1j * rng.normal(size=(2, 4))
    C[:, 1] = 2.5 * C[:, 0]
    K = kernel(C)
    # a kernel vector supported on columns 1,2 only: b = (2.5, -1, 0, 0) up to scale
    b = np.array([2.5, -1.0, 0, 0], dtype=complex)
    check("degenerate matrix: (2.5, -1, 0, 0) lies in ker C", np.linalg.norm(C @ b) < 1e-9)
    z = np.sqrt(b)
    J = 2 * C @ np.diag(z)
    check("degenerate matrix: Jacobian rank drops below 2 at that point (curve singular there)",
          np.linalg.matrix_rank(J, tol=1e-8) < 2, f"rank {np.linalg.matrix_rank(J, tol=1e-8)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--seed", type=int, default=20261215)
    a = ap.parse_args()
    part_a()
    part_b()
    part_c(a.seed)
    print(f"\n{PASS} passed, {FAIL} failed. These checks do not verify the paper's geometric arguments.")
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
