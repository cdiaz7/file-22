# -*- coding: utf-8 -*-
"""
Sonda R2 — compara la reconciliacion ACTUAL (buggy) de ElectreTriNC.assign
contra la CORREGIDA propuesta, sobre la calibracion EXACTA de las Figuras 3-4
(datos-engine + q=0.08 p=0.20 v=0.55), SIN tocar los PNG ni el engine.

Objetivo: saber si corregir R2 cambia las trayectorias de la Figura 4 (y por
tanto rompe las figuras ya verificadas en R1).
"""
import numpy as np
from mm5_engine import (MaturityAIAgent, BWMExpert, bayesian_bwm, ElectreTriNC)

INDICATORS = ["Planning/Lifecycle", "Systems Integration",
              "Operation&Maintenance", "Emissions/LCA", "Collaboration"]
N = len(INDICATORS)
EXPERT_WEIGHTS = [0.6, 0.4]
LINGUISTIC = [
    [["H", "MH"], ["H", "H"], ["ML", "M"], ["MH", "M"], ["H", "MH"]],      # S3
    [["MH", "M"], ["H", "MH"], ["L", "ML"], ["M", "ML"], ["MH", "H"]],     # S4
    [["VH", "H"], ["VH", "VH"], ["VL", "L"], ["L", "VL"], ["H", "MH"]],     # S5
]
PROJECT_IDS = ["S3", "S4", "S5"]
perf = MaturityAIAgent._interpret_inputs(LINGUISTIC, EXPERT_WEIGHTS)

BWM_EXPERTS = [
    BWMExpert(0, 3, [1, 2, 3, 8, 2], [8, 4, 3, 1, 4]),
    BWMExpert(2, 3, [2, 3, 1, 7, 3], [6, 3, 8, 1, 3]),
]
weights, _ = bayesian_bwm(BWM_EXPERTS, N, seed=42)
CATS = [np.array([[v] * N]) for v in (0.10, 0.30, 0.50, 0.70, 0.90)]
Q, P, V = 0.08, 0.20, 0.55


def make_sorter(lam):
    return ElectreTriNC(categories_refs=CATS, weights=weights,
                        q_thr=np.full(N, Q), p_thr=np.full(N, P),
                        v_thr=np.full(N, V), lam=lam)


def assign_old(s, alt):
    """Replica EXACTA del assign actual de mm5_engine.py (final = descending)."""
    n_cat = len(s.categories_refs)

    def alt_atleast(refs):
        return np.mean([s.credibility(alt, r) >= s.lam for r in refs]) >= 0.5

    def cat_strictly_better(refs):  # version actual (no exige estricta)
        return np.mean([s.credibility(r, alt) >= s.lam for r in refs]) >= 0.5

    descending = 0
    found = False
    for c in range(n_cat - 1, -1, -1):
        refs = s.categories_refs[c]
        if alt_atleast(refs) and not cat_strictly_better(refs):
            descending = c
            found = True
            break
    if not found:
        for c in range(n_cat - 1, -1, -1):
            if alt_atleast(s.categories_refs[c]):
                descending = c
                break
    ascending = n_cat - 1
    for c in range(n_cat):
        if not cat_strictly_better(s.categories_refs[c]):
            ascending = c
            break
    final = descending if descending != ascending else descending
    return final, descending, ascending


def assign_new(s, alt):
    """Reconciliacion TRI-nC corregida y documentada.
    pessimistic (descendente): categoria mas alta cuyos perfiles de referencia
        la alternativa supera al nivel de credibilidad lambda.
    optimistic (ascendente): la categoria mas baja que es ESTRICTAMENTE mejor
        que la alternativa fija el techo; la alternativa queda justo debajo.
    final = min(pessimistic, optimistic): un veto solo puede empujar la clase
        HACIA ABAJO (no compensatorio)."""
    n_cat = len(s.categories_refs)

    def alt_outranks(refs):
        return np.mean([s.credibility(alt, r) >= s.lam for r in refs]) >= 0.5

    def cat_outranks(refs):
        return np.mean([s.credibility(r, alt) >= s.lam for r in refs]) >= 0.5

    def cat_strictly_better(refs):
        return cat_outranks(refs) and not alt_outranks(refs)

    pessimistic = 0
    for c in range(n_cat - 1, -1, -1):
        if alt_outranks(s.categories_refs[c]):
            pessimistic = c
            break

    optimistic = n_cat - 1
    for c in range(n_cat):
        if cat_strictly_better(s.categories_refs[c]):
            optimistic = max(c - 1, 0)
            break

    final = min(pessimistic, optimistic)
    return final, pessimistic, optimistic


lam_grid = np.round(np.arange(0.50, 0.80 + 1e-9, 0.025), 3)

print("=== Demo @ lam=0.65 (etiquetas radar Fig 3a) ===")
s65 = make_sorter(0.65)
for pid, row in zip(PROJECT_IDS, perf):
    fo, do, ao = assign_old(s65, row)
    fn, pn, on = assign_new(s65, row)
    print(f"  {pid}: OLD final=C{fo+1} (d={do},a={ao})   "
          f"NEW final=C{fn+1} (pess={pn},opt={on})")

print("\n=== Trayectorias sobre el grid de lambda (Figura 4) ===")
any_diff = False
for pid, row in zip(PROJECT_IDS, perf):
    to, tn = [], []
    for lam in lam_grid:
        s = make_sorter(lam)
        to.append(assign_old(s, row)[0])
        tn.append(assign_new(s, row)[0])
    diff = to != tn
    any_diff = any_diff or diff
    print(f"\n  {pid}  {'<<< DIFIERE' if diff else '(identico)'}")
    print("   OLD:", " ".join(f"{l:.3f}:C{c+1}" for l, c in zip(lam_grid, to)))
    print("   NEW:", " ".join(f"{l:.3f}:C{c+1}" for l, c in zip(lam_grid, tn)))

print("\n>>> RESULTADO:", "LAS TRAYECTORIAS CAMBIAN — las figuras se verian afectadas"
      if any_diff else "TRAYECTORIAS IDENTICAS — la correccion R2 preserva las figuras")
