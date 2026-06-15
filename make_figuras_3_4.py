# -*- coding: utf-8 -*-
"""
Figuras 3 y 4 del Artículo 3 — script único y reproducible
==========================================================
Genera:
  - Figura3_perfiles_pesos.png   : (a) radar q-ROF S3/S4/S5 + (b) pesos Bayesian-BWM
  - Figura4_sensibilidad_lambda.png : barrido de sensibilidad de lambda en [0.50, 0.80]

Calibración (la verificada en RESULTADOS_VERIFICACION.md, Salida 4):
  datos linguísticos = demo de mm5_engine.py (S3/S4/S5, 2 expertos 0.6/0.4)
  umbrales ELECTRE TRI-nC: q=0.08, p=0.20, v=0.55 ; lambda=0.65 (reporte)
  pesos Bayesian-BWM con seed=42 -> Plan 0.248, Collab 0.233, SysInt 0.232,
  O&M 0.163, Emis 0.124 (los del §5.2 y la Figura 3b).

Dependencias: numpy, matplotlib + mm5_engine.py en el mismo directorio.
"""
import numpy as np
import matplotlib.pyplot as plt

from mm5_engine import (MaturityAIAgent, BWMExpert, bayesian_bwm,
                        ElectreTriNC, CATEGORY_LABELS)

# ----------------------------------------------------------------------
# 1. Datos y modelo (idénticos a la demo de mm5_engine.py, salvo umbrales)
# ----------------------------------------------------------------------
INDICATORS = ["Planning/Lifecycle", "Systems Integration",
              "Operation&Maintenance", "Emissions/LCA", "Collaboration"]
SHORT = ["Plan/LC", "Sys.Int", "O&M", "Emis/LCA", "Collab"]
N = len(INDICATORS)

EXPERT_WEIGHTS = [0.6, 0.4]
LINGUISTIC = [
    # S3
    [["H", "MH"], ["H", "H"], ["ML", "M"], ["MH", "M"], ["H", "MH"]],
    # S4
    [["MH", "M"], ["H", "MH"], ["L", "ML"], ["M", "ML"], ["MH", "H"]],
    # S5 (fuerte en tecnología, débil en O&M)
    [["VH", "H"], ["VH", "VH"], ["VL", "L"], ["L", "VL"], ["H", "MH"]],
]
PROJECT_IDS = ["S3", "S4", "S5"]

perf = MaturityAIAgent._interpret_inputs(LINGUISTIC, EXPERT_WEIGHTS)

BWM_EXPERTS = [
    BWMExpert(best_idx=0, worst_idx=3,
              best_to_others=[1, 2, 3, 8, 2],
              others_to_worst=[8, 4, 3, 1, 4]),
    BWMExpert(best_idx=2, worst_idx=3,
              best_to_others=[2, 3, 1, 7, 3],
              others_to_worst=[6, 3, 8, 1, 3]),
]
weights, _credal = bayesian_bwm(BWM_EXPERTS, N, seed=42)

CATS = [np.array([[v] * N]) for v in (0.10, 0.30, 0.50, 0.70, 0.90)]
Q_THR, P_THR, V_THR = 0.08, 0.20, 0.55     # umbrales que reproducen Figs. 3-4
LAMBDA_REPORT = 0.65


def make_sorter(lam):
    return ElectreTriNC(categories_refs=CATS, weights=weights,
                        q_thr=np.full(N, Q_THR), p_thr=np.full(N, P_THR),
                        v_thr=np.full(N, V_THR), lam=lam)


# Categorías al lambda de reporte (para las etiquetas de la leyenda del radar)
cats_at_report = [make_sorter(LAMBDA_REPORT).assign(row)[0] for row in perf]

# ----------------------------------------------------------------------
# 2. Estilo común
# ----------------------------------------------------------------------
NAVY, GOLD, TEAL = "#1f3a5f", "#c5a14e", "#2e7d7b"
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.edgecolor": "#888888",
    "axes.labelcolor": "#333333",
    "text.color": "#333333",
    "xtick.color": "#333333",
    "ytick.color": "#333333",
})
STYLES = [dict(color=NAVY, ls="-",  marker="o"),
          dict(color=GOLD, ls="--", marker="D"),
          dict(color=TEAL, ls="-.", marker="^")]

# ----------------------------------------------------------------------
# 3. FIGURA 3 — (a) radar de perfiles q-ROF + (b) pesos Bayesian-BWM
# ----------------------------------------------------------------------
fig = plt.figure(figsize=(8.2, 3.4))
ax_r = fig.add_subplot(1, 2, 1, projection="polar")
ax_b = fig.add_subplot(1, 2, 2)

# --- (a) radar: eje superior = Sys.Int, sentido horario (como el original)
radar_order = [1, 0, 4, 3, 2]            # Sys.Int, Plan/LC, Collab, Emis/LCA, O&M
labels_r = [SHORT[i] for i in radar_order]
theta = np.linspace(0, 2 * np.pi, len(radar_order), endpoint=False)
theta_closed = np.concatenate([theta, theta[:1]])

ax_r.set_theta_zero_location("N")
ax_r.set_theta_direction(-1)
for k, (pid, row) in enumerate(zip(PROJECT_IDS, perf)):
    vals = np.array([row[i] for i in radar_order])
    vals_closed = np.concatenate([vals, vals[:1]])
    st = STYLES[k]
    ax_r.plot(theta_closed, vals_closed, color=st["color"], ls=st["ls"],
              lw=1.4, marker=None,
              label=f"{pid} ({CATEGORY_LABELS[cats_at_report[k]].split()[0]})")
    ax_r.fill(theta_closed, vals_closed, color=st["color"], alpha=0.06)

ax_r.set_xticks(theta)
ax_r.set_xticklabels(labels_r, fontsize=8.5)
ax_r.set_rlabel_position(25)
ax_r.set_ylim(0, 1.0)
ax_r.set_yticks([0.25, 0.50, 0.75, 1.00])
ax_r.set_yticklabels(["0.25", "0.50", "0.75", "1.00"], fontsize=7)
ax_r.grid(color="#cccccc", lw=0.6)
ax_r.spines["polar"].set_color("#cccccc")
ax_r.set_title("(a) q-ROF indicator profiles", fontsize=9.5, pad=14)
ax_r.legend(loc="upper center", bbox_to_anchor=(0.5, -0.10), ncol=3,
            frameon=False, fontsize=8, handlelength=2.2)

# --- (b) pesos ordenados de mayor a menor
order = np.argsort(weights)[::-1]
names_sorted = [SHORT[i] for i in order]
w_sorted = weights[order]
ypos = np.arange(len(order))[::-1]
ax_b.barh(ypos, w_sorted, height=0.55, color=NAVY)
for y, w in zip(ypos, w_sorted):
    ax_b.text(w + 0.006, y, f"{w:.3f}", va="center", fontsize=8)
ax_b.set_yticks(ypos)
ax_b.set_yticklabels(names_sorted, fontsize=8.5)
ax_b.set_xlim(0, 0.30)
ax_b.set_xlabel("Bayesian-BWM weight", fontsize=9)
ax_b.set_title("(b) Criteria weights (credal posterior mean)", fontsize=9.5)
ax_b.spines[["top", "right"]].set_visible(False)
ax_b.tick_params(axis="x", labelsize=8)
ax_b.grid(axis="x", color="#e3e3e3", lw=0.6)
ax_b.set_axisbelow(True)

fig.tight_layout(w_pad=3.0)
fig.savefig("Figura3_perfiles_pesos.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ----------------------------------------------------------------------
# 4. FIGURA 4 — sensibilidad de lambda
# ----------------------------------------------------------------------
lam_grid = np.round(np.arange(0.50, 0.80 + 1e-9, 0.025), 3)
trajectories = {pid: [] for pid in PROJECT_IDS}
for lam in lam_grid:
    sorter = make_sorter(lam)
    for pid, row in zip(PROJECT_IDS, perf):
        trajectories[pid].append(sorter.assign(row)[0])

fig, ax = plt.subplots(figsize=(8.2, 3.4))
ax.axvspan(0.60, 0.70, color="#eaece2", zorder=0)
ax.text(0.65, 4.78, "stability window", ha="center", va="top",
        fontsize=9.5, style="italic", color="#7a7d3f")

# pequeño desplazamiento vertical para que las trayectorias solapadas se vean
offsets = [0.05, 0.0, -0.05]
for k, pid in enumerate(PROJECT_IDS):
    st = STYLES[k]
    y = np.array(trajectories[pid], float) + 1 + offsets[k]   # C1..C5 -> 1..5
    ax.plot(lam_grid, y, color=st["color"], ls=st["ls"], marker=st["marker"],
            lw=1.6, ms=4.5, drawstyle="steps-post", label=f"Project {pid}",
            zorder=3)

ax.set_xlabel("Credibility threshold λ", fontsize=10)
ax.set_ylabel("Maturity category", fontsize=10)
ax.set_ylim(0.5, 5.1)
ax.set_yticks([1, 2, 3, 4, 5])
ax.set_yticklabels(["C1", "C2", "C3", "C4", "C5"])
ax.set_xlim(0.488, 0.812)
ax.set_xticks([0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80])
ax.spines[["top", "right"]].set_visible(False)
ax.grid(axis="y", color="#e3e3e3", lw=0.6)
ax.set_axisbelow(True)
ax.legend(loc="upper right", frameon=False, fontsize=9)

fig.tight_layout()
fig.savefig("Figura4_sensibilidad_lambda.png", dpi=300, bbox_inches="tight")
plt.close(fig)

# ----------------------------------------------------------------------
# 5. Verificación impresa contra las figuras del artículo
# ----------------------------------------------------------------------
print("Pesos Bayesian-BWM (seed=42):",
      {s: round(float(w), 3) for s, w in zip(SHORT, weights)})
print(f"Categorías a lambda={LAMBDA_REPORT}:",
      {pid: CATEGORY_LABELS[c] for pid, c in zip(PROJECT_IDS, cats_at_report)})
for pid in PROJECT_IDS:
    traj = " ".join(f"{l:.3f}:C{c+1}"
                    for l, c in zip(lam_grid, trajectories[pid]))
    print(f"  {pid}: {traj}")
print("\n[Figura3_perfiles_pesos.png y Figura4_sensibilidad_lambda.png escritas]")
