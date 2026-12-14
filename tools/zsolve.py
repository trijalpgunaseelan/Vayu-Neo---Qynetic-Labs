#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright (c) 2026 Qynetic Labs Private Limited
"""2-D field solver for trace impedance, sized for the proposed Vayu Neo 8-layer stack-up.

The solver (solve, energy, geometry) is copied unchanged from Vayu One `scripts/kicad/zsolve.py`
(commit 20c99d2), where it matched JLC's impedance report on JLC12121H-2313. It solves Laplace's
equation on a uniform grid with variable permittivity; Z0 = 1 / (c * sqrt(C * C_air)). Rectangular
trace cross-section, so results read about 2 % low against JLC's trapezoid etch.

usage: python3 tools/zsolve.py [--json docs/evidence/stage4-impedance.json]
"""
import json
import sys

import numpy as np
from scipy.sparse.linalg import spsolve
C0 = 299792458.0
EPS0 = 8.854187817e-12


def solve(shape, eps, fixed):
    """eps: (ny,nx) cell permittivity; fixed: bool mask + values (ny+1,nx+1) for conductor nodes.
    Outer boundary nodes are 0 V (ground planes / far boundary). Returns node potential (ny+1,nx+1)."""
    mask, vals = fixed
    ny, nx = shape
    NY, NX = ny + 1, nx + 1
    pad = np.pad(eps, 1, mode='edge')                      # pad[j+1,i+1] = cell (j,i)
    J, I = np.mgrid[0:NY, 0:NX]
    er = 0.5 * (pad[J, I + 1] + pad[J + 1, I + 1])          # coupling to node (j, i+1)
    el = 0.5 * (pad[J, I] + pad[J + 1, I])
    eu = 0.5 * (pad[J + 1, I] + pad[J + 1, I + 1])
    ed = 0.5 * (pad[J, I] + pad[J, I + 1])
    bnd = (J == 0) | (J == NY - 1) | (I == 0) | (I == NX - 1)
    dirich = bnd | mask
    k = (J * NX + I).ravel()
    free = ~dirich.ravel()
    rows, cols, data = [k[dirich.ravel()]], [k[dirich.ravel()]], [np.ones(dirich.sum())]
    fk = k[free]
    rows.append(fk); cols.append(fk); data.append((er + el + eu + ed).ravel()[free])
    for dj, di, e in ((0, 1, er), (0, -1, el), (1, 0, eu), (-1, 0, ed)):
        rows.append(fk); cols.append(fk + dj * NX + di); data.append(-e.ravel()[free])
    from scipy.sparse import coo_matrix
    A = coo_matrix((np.concatenate(data), (np.concatenate(rows), np.concatenate(cols))), shape=(NY * NX, NY * NX)).tocsr()
    b = np.where(mask, vals, 0.0).ravel()
    return spsolve(A, b).reshape(NY, NX)


def energy(V, eps, d):
    """field energy per unit length / eps0 (uniform grid spacing d cancels in 2D)."""
    ex = (V[:-1, 1:] - V[:-1, :-1] + V[1:, 1:] - V[1:, :-1]) / 2
    ey = (V[1:, :-1] - V[:-1, :-1] + V[1:, 1:] - V[:-1, 1:]) / 2
    return 0.5 * np.sum(eps * (ex ** 2 + ey ** 2))


def geometry(kind, w, s, t, h_below, h_above, er, d, mask=(0.015, 3.8), span=None, diff=False):
    """kind 'strip': planes at bottom and top; 'micro': plane at bottom, air above (with solder mask).
    Returns Z (single) or Zdiff."""
    n_b = int(round(h_below / d))
    n_t = max(1, int(round(t / d)))
    if kind == 'strip':
        n_a = int(round(h_above / d))
        ny = n_b + n_t + n_a
    else:
        n_m = int(round(mask[0] / d))
        n_air = int(round(max(0.5, 6 * (h_below + t)) / d))
        ny = n_b + n_t + n_m + n_air
    total_w = (2 * w + s if diff else w) + 2 * max(0.6, 8 * (h_below + h_above + t) if kind == 'strip' else 10 * (h_below + t))
    nx = int(round(total_w / d))
    nw = max(1, int(round(w / d)))
    ns = int(round(s / d))
    x0 = (nx - ((2 * nw + ns) if diff else nw)) // 2

    def build(with_diel):
        eps = np.ones((ny, nx))
        if with_diel:
            if kind == 'strip':
                eps[:, :] = er
            else:
                eps[:n_b + n_t, :] = er  # substrate (trace embedded height region treated as substrate-filled around? no: air/mask)
                eps[n_b:n_b + n_t, :] = mask[1]  # mask fills between traces at trace height
                eps[n_b + n_t:n_b + n_t + int(round(mask[0] / d)), :] = mask[1]
        return eps

    traces = [(x0, x0 + nw)] + ([(x0 + nw + ns, x0 + 2 * nw + ns)] if diff else [])
    fm = np.zeros((ny + 1, nx + 1), bool)
    fv = np.zeros((ny + 1, nx + 1))
    pot = [1.0, -1.0] if diff else [1.0]
    for (a, bnd), v in zip(traces, pot):
        fm[n_b:n_b + n_t + 1, a:bnd + 1] = True
        fv[n_b:n_b + n_t + 1, a:bnd + 1] = v
    fixed = (fm, fv)
    # planes: bottom row j=0 (and top row for stripline) are 0 by boundary; side and top-air boundaries 0 (far away)
    res = []
    for wd in (True, False):
        eps = build(wd)
        V = solve((ny, nx), eps, fixed)
        res.append(energy(V, eps, d))
    We, W0 = res
    # single: W = C V^2 / 2 -> C = 2W ; odd mode (+1/-1): W = C_odd -> C_odd = W
    k = 1.0 if diff else 2.0
    C, Ca = k * We * EPS0, k * W0 * EPS0
    z = 1.0 / (C0 * np.sqrt(C * Ca))
    return 2 * z if diff else z


# ---------------------------------------------------------------- Vayu Neo proposal (Stage 4)
# 8 layers, 1.6 mm. Dk 4.3 is JLC's internal value for its standard prepregs (Vayu One, JLC reply
# 20 October 2026). Thicknesses are our request; JLC returns its nearest standard stack (OI-FAB-01).
#   L1 sig  | PP 0.100 | L2 GND | core 0.130 | L3 sig | PP 0.130 | L4 GND | core ~0.71 | L5 PWR |
#   PP 0.130 | L6 sig | core 0.130 | L7 GND | PP 0.100 | L8 sig
NEO = dict(pp_out=0.100, h_in=0.130, er=4.3, t_in=0.0152, t_out=0.035, mask=(0.015, 3.8))
MIN_W = 0.089  # JLC minimum track outside BGA fan-out (3.5 mil, Vayu One JLC reply 23 October 2026)

TARGETS = [  # (class, kind, target ohm, tolerance)
    ("SE_50", "se", 50.0), ("DDR_SE_40", "se", 40.0), ("USB_90", "diff", 90.0),
    ("DIFF_100", "diff", 100.0), ("DDR_DIFF_80", "diff", 80.0), ("ETH_100", "diff", 100.0),
]


def z_of(layer, w, s=0.0, diff=False, d=0.0025):
    st = NEO
    if layer == "inner":
        return geometry("strip", w, s, st["t_in"], st["h_in"], st["h_in"], st["er"], d, diff=diff)
    return geometry("micro", w, s, st["t_out"], st["pp_out"], 0, st["er"], d, mask=st["mask"], diff=diff)


def find_w(layer, target, s_eq_w=False, lo=0.05, hi=0.40, d=0.005):
    """Width for a target (Z falls as w grows). With s_eq_w, a pair with gap = width."""
    for _ in range(12):
        mid = 0.5 * (lo + hi)
        z = z_of(layer, mid, mid, True, d) if s_eq_w else z_of(layer, mid, d=d)
        if z > target:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi), 3)


def find_s(layer, w, target, lo=0.06, hi=0.60, d=0.005):
    """Gap for a differential target at width w (Zdiff rises with s)."""
    for _ in range(12):
        mid = 0.5 * (lo + hi)
        if z_of(layer, w, mid, True, d) < target:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi), 3)


def solve_diff(layer, target):
    """Gap = width where that gives w >= MIN_W; otherwise w = MIN_W and solve the gap."""
    w = find_w(layer, target, s_eq_w=True)
    if w >= MIN_W:
        return w, w
    return MIN_W, find_s(layer, MIN_W, target)


def main():
    out = sys.argv[sys.argv.index("--json") + 1] if "--json" in sys.argv else None
    rows = []
    for layer in ("outer", "inner"):
        for cls, kind, target in TARGETS:
            if kind == "se":
                w = find_w(layer, target)
                z = z_of(layer, w)
                rows.append(dict(layer=layer, cls=cls, target=target, w=w, s=None, z=round(float(z), 1)))
            else:
                w, s = solve_diff(layer, target)
                z = z_of(layer, w, s, True) if s else float("nan")
                rows.append(dict(layer=layer, cls=cls, target=target, w=w, s=s, z=round(float(z), 1)))
    bad = [r for r in rows if r["s"] is None and "SE" not in r["cls"] or r["w"] < MIN_W - 1e-6
           or abs(r["z"] - r["target"]) > 0.03 * r["target"]]
    for r in rows:
        g = f"s {r['s']:.3f}" if r["s"] else "     -   "
        print(f"info  zsolve  {r['layer']:5s} {r['cls']:12s} w {r['w']:.3f} {g}  {r['z']:5.1f} ohm (target {r['target']:.0f})")
    st = "passed" if not bad else "failed"
    print(f"{st}  zsolve  {len(rows)} targets solved on the proposed stack, {len(bad)} outside 3 % or below {MIN_W} mm")
    if out:
        json.dump({"stage": 4, "check": "impedance solve", "stack": NEO, "min_track_mm": MIN_W,
                   "rows": rows, "status": st, "note": "proposal; JLC confirms the stack and impedance (OI-FAB-01)"},
                  open(out, "w"), indent=2)
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
