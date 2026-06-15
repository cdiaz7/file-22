"""
MM 5.0 — LAMBDA SENSITIVITY ANALYSIS
====================================
Sweeps the ELECTRE TRI-nC credibility threshold (lambda) and records how each
project's maturity classification changes. Produces:
  - a per-project classification curve over lambda,
  - stability metrics (modal class, share of lambda-grid at modal class,
    switching points),
  - a robustness flag (stable / borderline / volatile).

Rationale (for the paper): TRI-nC assignments are conditional on lambda; a Q1
reviewer will ask whether conclusions are robust to this parameter. This module
turns that vulnerability into reported evidence.

Author: Carlos Alejandro Diaz Schery (artefact design). Dependencies: numpy + local modules.
"""

from __future__ import annotations
import json
import numpy as np
from dataclasses import dataclass, asdict

from mm5_engine import ElectreTriNC, CATEGORY_LABELS
from mm5_agent import (
    MM5MaturityAgent, AssessmentInput, BWMExpert,
)


@dataclass
class SensitivityRow:
    project_id: str
    lambdas: list
    categories: list            # category index per lambda
    category_labels: list
    modal_category: int
    modal_label: str
    modal_share: float          # fraction of lambda grid at modal class
    switch_points: list         # lambdas where the class changes
    robustness: str             # "stable" | "borderline" | "volatile"


def lambda_sensitivity(indicators, sorter_params, csf_library, capability_map,
                       inputs, expert_weights, experts,
                       lam_min=0.50, lam_max=0.80, step=0.025):
    """sorter_params: dict with q_thr, p_thr, v_thr arrays and category profiles.
    Returns {project_id: SensitivityRow}."""
    n = len(indicators)
    lambdas = np.round(np.arange(lam_min, lam_max + 1e-9, step), 3)

    # Pre-compute performance + weights ONCE (independent of lambda)
    base_sorter_factory = lambda w: ElectreTriNC(
        categories_refs=sorter_params["cats"], weights=w,
        q_thr=sorter_params["q"], p_thr=sorter_params["p"],
        v_thr=sorter_params["v"], lam=lam_min)
    agent = MM5MaturityAgent(indicators, base_sorter_factory,
                             csf_library, capability_map)
    perf = agent.interpret(inputs, expert_weights)
    agent.fit_weights(experts)
    weights = agent._weights

    # Sweep lambda
    traj = {inp.project_id: [] for inp in inputs}
    for lam in lambdas:
        sorter = ElectreTriNC(
            categories_refs=sorter_params["cats"], weights=weights,
            q_thr=sorter_params["q"], p_thr=sorter_params["p"],
            v_thr=sorter_params["v"], lam=float(lam))
        for inp, row in zip(inputs, perf):
            cat, _, _ = sorter.assign(row)
            traj[inp.project_id].append(int(cat))

    # Summarise
    out = {}
    for pid, cats_seq in traj.items():
        cats_arr = np.array(cats_seq)
        vals, counts = np.unique(cats_arr, return_counts=True)
        modal = int(vals[np.argmax(counts)])
        modal_share = float(counts.max() / len(cats_arr))
        switches = [float(lambdas[i]) for i in range(1, len(cats_arr))
                    if cats_arr[i] != cats_arr[i - 1]]
        n_distinct = len(vals)
        if n_distinct == 1:
            robustness = "stable"
        elif n_distinct == 2 and modal_share >= 0.6:
            robustness = "borderline"
        else:
            robustness = "volatile"
        out[pid] = SensitivityRow(
            project_id=pid, lambdas=[float(x) for x in lambdas],
            categories=cats_seq,
            category_labels=[CATEGORY_LABELS[c] for c in cats_seq],
            modal_category=modal, modal_label=CATEGORY_LABELS[modal],
            modal_share=round(modal_share, 3), switch_points=switches,
            robustness=robustness)
    return out


def render_report(rows: dict) -> str:
    lines = ["==================== LAMBDA SENSITIVITY ANALYSIS ====================",
             f"Grid: lambda from {rows[list(rows)[0]].lambdas[0]} to "
             f"{rows[list(rows)[0]].lambdas[-1]} "
             f"({len(rows[list(rows)[0]].lambdas)} points)", ""]
    for pid, r in rows.items():
        lines.append(f"--- Project {pid} ---")
        lines.append(f"  Modal class      : {r.modal_label} "
                     f"(stable over {r.modal_share*100:.0f}% of the grid)")
        lines.append(f"  Robustness       : {r.robustness.upper()}")
        if r.switch_points:
            sw = ", ".join(f"lambda={x}" for x in r.switch_points)
            lines.append(f"  Switching points : {sw}")
        else:
            lines.append(f"  Switching points : none (invariant to lambda)")
        # compact trajectory
        traj = " ".join(f"{lam:.3f}:{CATEGORY_LABELS[c].split()[0]}"
                        for lam, c in zip(r.lambdas, r.categories))
        lines.append(f"  Trajectory       : {traj}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    indicators = ["Planning/Lifecycle", "Systems Integration",
                  "Operation&Maintenance", "Emissions/LCA", "Collaboration"]
    n = len(indicators)
    capability_map = {"Planning/Lifecycle": "sensing",
                      "Systems Integration": "reconfiguring",
                      "Operation&Maintenance": "seizing",
                      "Emissions/LCA": "sensing",
                      "Collaboration": "reconfiguring"}
    csf_library = {2: ["a", "b"], 3: ["c", "d"], 4: ["e", "f"]}

    sorter_params = {
        "cats": [np.full((1, n), v) for v in (0.10, 0.30, 0.50, 0.70, 0.90)],
        "q": np.full(n, 0.08), "p": np.full(n, 0.20), "v": np.full(n, 0.55),
    }

    inputs = [
        AssessmentInput("S3", "construction", {
            "Planning/Lifecycle": ["H", "MH"], "Systems Integration": ["H", "H"],
            "Operation&Maintenance": ["MH", "M"], "Emissions/LCA": ["MH", "M"],
            "Collaboration": ["H", "MH"]}),
        AssessmentInput("S4", "construction", {
            "Planning/Lifecycle": ["MH", "M"], "Systems Integration": ["H", "MH"],
            "Operation&Maintenance": ["M", "ML"], "Emissions/LCA": ["M", "ML"],
            "Collaboration": ["MH", "H"]}),
        AssessmentInput("S5", "maintenance", {
            "Planning/Lifecycle": ["VH", "H"], "Systems Integration": ["VH", "VH"],
            "Operation&Maintenance": ["L", "ML"], "Emissions/LCA": ["ML", "L"],
            "Collaboration": ["H", "MH"]}),
    ]
    expert_weights = [0.6, 0.4]
    experts = [
        BWMExpert(0, 3, [1, 2, 3, 8, 2], [8, 4, 3, 1, 4]),
        BWMExpert(2, 3, [2, 3, 1, 7, 3], [6, 3, 8, 1, 3]),
    ]

    rows = lambda_sensitivity(indicators, sorter_params, csf_library,
                              capability_map, inputs, expert_weights, experts,
                              lam_min=0.50, lam_max=0.80, step=0.025)
    print(render_report(rows))

    # JSON for visualization
    payload = {pid: asdict(r) for pid, r in rows.items()}
    with open("sensitivity_output.json", "w") as f:
        json.dump(payload, f)
    print("[sensitivity_output.json written]")
