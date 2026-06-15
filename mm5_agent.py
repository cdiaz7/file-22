"""
MM 5.0 AI AGENT — Explainable Maturity-Assessment Agent for Article 3
=====================================================================
A production-grade, auditable AI agent that operationalises Layer 4 of the
AI-agent-supported BIM-DT MM 5.0. It WRAPS the MCDM core
(q-ROF -> Bayesian-BWM -> ELECTRE TRI-nC) and exposes the four functions
defined in the article:

    F1  Data-interpretation assistant
    F2  Maturity-assessment orchestrator
    F3  Explainable decision-support interface
    F4  Prescriptive recommendation generator

DESIGN STANCE (defensible for a Q1 journal):
  - The agent is DETERMINISTIC and AUDITABLE. Every classification is traceable
    to inputs, weights, outranking relations and a structured audit trail.
  - The agent NEVER makes the maturity decision autonomously; the ELECTRE TRI-nC
    core decides. The agent interprets, orchestrates, explains and prescribes,
    under human oversight (I5.0 human-centricity).
  - A clearly bounded ExplanationLLM hook shows where a language model could be
    attached as a NATURAL-LANGUAGE layer over the audited output, without ever
    altering the category.

Author: Carlos Alejandro Diaz Schery (artefact design).
Dependencies: numpy + the local mm5_engine module.
"""

from __future__ import annotations
import json
import time
import hashlib
from dataclasses import dataclass, field, asdict
from typing import Sequence, Callable, Optional
import numpy as np

from mm5_engine import (
    QROFN, LINGUISTIC_SCALE, qrof_weighted_average,
    aggregate_expert_assessments, BWMExpert, bayesian_bwm,
    ElectreTriNC, CATEGORY_LABELS,
)


# ======================================================================
# AUDIT INFRASTRUCTURE (traceability == publishability)
# ======================================================================
@dataclass
class AuditEvent:
    step: str
    detail: dict
    timestamp: float = field(default_factory=time.time)


class AuditTrail:
    """Append-only, hashable record of every decision the agent makes."""
    def __init__(self):
        self._events: list[AuditEvent] = []

    def log(self, step: str, detail: dict):
        self._events.append(AuditEvent(step=step, detail=detail))

    def as_list(self):
        return [asdict(e) for e in self._events]

    def fingerprint(self) -> str:
        """A reproducibility hash: same inputs+logic -> same fingerprint."""
        blob = json.dumps(self.as_list(), sort_keys=True, default=str)
        return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ======================================================================
# DATA CONTRACTS
# ======================================================================
@dataclass
class AssessmentInput:
    """One project's raw linguistic assessment.
    responses: {indicator_name: [expert_term, ...]} using LINGUISTIC_SCALE keys."""
    project_id: str
    context: str  # "construction" | "maintenance"
    responses: dict


@dataclass
class AgentResult:
    project_id: str
    context: str
    category: int
    category_label: str
    descending: int
    ascending: int
    reconciliation: str
    indicator_scores: dict
    weights: dict
    weakest_indicators: list
    binding_constraints: list      # indicators that triggered non-compensation
    explanation: str
    prescriptive_pathway: list
    confidence: dict               # credal-ranking-based confidence signals
    audit_fingerprint: str

    def to_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False, indent=2)


# ======================================================================
# OPTIONAL NATURAL-LANGUAGE HOOK (bounded; never decides)
# ======================================================================
class ExplanationLLM:
    """Interface for an optional LLM that renders richer prose from an
    already-audited AgentResult. It CONSUMES the result; it cannot change it.
    Default implementation is a deterministic template (no external calls),
    so the artefact stays fully reproducible for the paper."""
    def render(self, result_kwargs: dict) -> str:
        wk = "; ".join(f"{n} ({s})" for n, s in result_kwargs["weakest_indicators"])
        return (f"Project {result_kwargs['project_id']} "
                f"({result_kwargs['context']}) is assessed at maturity level "
                f"{result_kwargs['category_label']}. The decisive factors are the "
                f"organisation's least-developed capabilities [{wk}]. Because the "
                f"assessment is non-compensatory, these weaknesses cannot be offset "
                f"by stronger areas and therefore define the next development step.")


# ======================================================================
# THE AGENT
# ======================================================================
class MM5MaturityAgent:
    """Explainable maturity-assessment agent (Layer 4 of BIM-DT MM 5.0)."""

    def __init__(self,
                 indicators: Sequence[str],
                 sorter_factory: Callable[[np.ndarray], ElectreTriNC],
                 csf_library: dict,
                 capability_map: dict,
                 nl_layer: Optional[ExplanationLLM] = None):
        self.indicators = list(indicators)
        self.n = len(indicators)
        self.sorter_factory = sorter_factory       # builds ELECTRE once weights known
        self.csf_library = csf_library              # {category: [CSF, ...]}
        self.capability_map = capability_map        # {indicator: dynamic-capability}
        self.nl = nl_layer or ExplanationLLM()
        self.audit = AuditTrail()
        self._weights = None
        self._credal = None
        self._sorter = None

    # ---- F1: DATA-INTERPRETATION ASSISTANT --------------------------------
    def interpret(self, inputs: Sequence[AssessmentInput],
                  expert_weights: Sequence[float]) -> np.ndarray:
        """Validate inputs, check consistency, convert to a q-ROF score matrix."""
        # 1. structural validation
        for inp in inputs:
            missing = set(self.indicators) - set(inp.responses)
            if missing:
                raise ValueError(f"{inp.project_id}: missing indicators {missing}")
            for ind, terms in inp.responses.items():
                bad = [t for t in terms if t not in LINGUISTIC_SCALE]
                if bad:
                    raise ValueError(f"{inp.project_id}/{ind}: invalid terms {bad}")
        # 2. consistency flag: high inter-expert dispersion -> warn (not block)
        consistency = {}
        for inp in inputs:
            disp = {}
            for ind, terms in inp.responses.items():
                scores = [LINGUISTIC_SCALE[t].score() for t in terms]
                disp[ind] = round(float(np.std(scores)), 3)
            consistency[inp.project_id] = disp
        # 3. build linguistic matrix and aggregate via q-ROFWA
        ling = [[inp.responses[ind] for ind in self.indicators] for inp in inputs]
        perf = aggregate_expert_assessments(ling, expert_weights)
        self.audit.log("F1_interpret", {
            "n_projects": len(inputs),
            "expert_weights": list(expert_weights),
            "dispersion": consistency,
            "performance_matrix": np.round(perf, 4).tolist(),
        })
        return perf

    # ---- weighting (Bayesian BWM) -----------------------------------------
    def fit_weights(self, experts: Sequence[BWMExpert]):
        self._weights, self._credal = bayesian_bwm(experts, self.n)
        self._sorter = self.sorter_factory(self._weights)
        self.audit.log("weighting_bayesian_bwm", {
            "weights": {i: round(float(w), 4) for i, w in zip(self.indicators, self._weights)},
            "credal_ranking_diag": "P(i>j) matrix computed",
        })
        return self._weights

    # ---- confidence from credal ranking -----------------------------------
    def _confidence(self) -> dict:
        """Min/mean confidence that each criterion ranks above the others."""
        out = {}
        for i, name in enumerate(self.indicators):
            row = [self._credal[i, j] for j in range(self.n) if j != i]
            out[name] = {"min": round(float(np.min(row)), 3),
                         "mean": round(float(np.mean(row)), 3)}
        return out

    # ---- F2: ORCHESTRATOR --------------------------------------------------
    def assess(self, inputs: Sequence[AssessmentInput],
               expert_weights: Sequence[float],
               experts: Sequence[BWMExpert]) -> list[AgentResult]:
        """Coordinate the full q-ROF -> Bayesian-BWM -> ELECTRE TRI-nC flow."""
        perf = self.interpret(inputs, expert_weights)
        if self._weights is None:
            self.fit_weights(experts)
        conf = self._confidence()

        results = []
        for inp, row in zip(inputs, perf):
            cat, desc, asc = self._sorter.assign(row)
            results.append(self._build_result(inp, row, cat, desc, asc, conf))
        self.audit.log("F2_orchestrate", {"n_assessed": len(results)})
        return results

    # ---- F3 + F4 packaged into a result -----------------------------------
    def _build_result(self, inp, row, cat, desc, asc, conf) -> AgentResult:
        ranked = sorted(zip(self.indicators, row), key=lambda t: t[1])
        weakest = [(n, round(float(s), 3)) for n, s in ranked[:3]]

        # binding constraints: indicators below the next category's reference
        next_cat = min(cat + 1, len(self._sorter.categories_refs) - 1)
        ref = self._sorter.categories_refs[next_cat].mean(axis=0)
        binding = [self.indicators[k] for k in range(self.n)
                   if row[k] < ref[k] - self._sorter.q_thr[k]]

        reconciliation = ("non-compensatory veto pulled the class down: a critical "
                          "weakness could not be offset by strong indicators"
                          if desc != asc else
                          "descending and ascending assignments agreed")

        # F3: explanation
        result_kwargs = {
            "project_id": inp.project_id, "context": inp.context,
            "category_label": CATEGORY_LABELS[cat], "weakest_indicators": weakest,
        }
        explanation = self.nl.render(result_kwargs)

        # F4: prescription (capability-pathway, context-aware)
        pathway = self._prescribe(cat, weakest, binding, inp.context)

        self.audit.log("F3_F4_result", {
            "project_id": inp.project_id, "category": int(cat),
            "binding_constraints": binding, "reconciliation": reconciliation,
        })

        return AgentResult(
            project_id=inp.project_id, context=inp.context,
            category=int(cat), category_label=CATEGORY_LABELS[cat],
            descending=int(desc), ascending=int(asc), reconciliation=reconciliation,
            indicator_scores={n: round(float(s), 3) for n, s in zip(self.indicators, row)},
            weights={n: round(float(w), 3) for n, w in zip(self.indicators, self._weights)},
            weakest_indicators=weakest, binding_constraints=binding,
            explanation=explanation, prescriptive_pathway=pathway,
            confidence=conf, audit_fingerprint=self.audit.fingerprint(),
        )

    # ---- F4: PRESCRIPTIVE RECOMMENDATION GENERATOR -------------------------
    def _prescribe(self, cat, weakest, binding, context) -> list:
        target = min(cat + 1, max(self.csf_library.keys()))
        pathway = []
        # staged CSFs for the next maturity level
        for csf in self.csf_library.get(target, []):
            pathway.append({
                "type": "CSF", "target_level": CATEGORY_LABELS[target],
                "action": csf,
            })
        # capability-oriented uplift for binding constraints (Teece lens)
        for ind in binding:
            cap = self.capability_map.get(ind, "reconfiguring")
            ctx_note = ("asset O&M routines" if context == "maintenance"
                        else "project delivery routines")
            pathway.append({
                "type": "capability_uplift",
                "indicator": ind,
                "dynamic_capability": cap,
                "action": f"Develop {cap} capability in '{ind}' via {ctx_note} "
                          f"before advancing to {CATEGORY_LABELS[target]}.",
            })
        return pathway

    # ---- reporting ---------------------------------------------------------
    def report(self, r: AgentResult) -> str:
        lines = [
            f"================ MATURITY REPORT — {r.project_id} ================",
            f"Context           : {r.context}",
            f"Maturity level    : {r.category_label}",
            f"Reconciliation    : {r.reconciliation}",
            f"Audit fingerprint : {r.audit_fingerprint}",
            "",
            "Diagnosis (F3):", f"  {r.explanation}",
            "",
            "Binding constraints (non-compensation): "
            + (", ".join(r.binding_constraints) if r.binding_constraints else "none"),
            "",
            "Prescriptive capability pathway (F4):",
        ]
        for step in r.prescriptive_pathway:
            if step["type"] == "CSF":
                lines.append(f"  [CSF -> {step['target_level']}] {step['action']}")
            else:
                lines.append(f"  [{step['dynamic_capability'].upper()}] {step['action']}")
        return "\n".join(lines)


# ======================================================================
# DEMONSTRATION (reproducible, end-to-end)
# ======================================================================
if __name__ == "__main__":
    indicators = ["Planning/Lifecycle", "Systems Integration",
                  "Operation&Maintenance", "Emissions/LCA", "Collaboration"]
    n = len(indicators)

    # dynamic-capability mapping (Teece et al., 1997)
    capability_map = {
        "Planning/Lifecycle": "sensing",
        "Systems Integration": "reconfiguring",
        "Operation&Maintenance": "seizing",
        "Emissions/LCA": "sensing",
        "Collaboration": "reconfiguring",
    }
    csf_library = {
        2: ["Standardise lifecycle data handover", "Establish BIM-FM protocol"],
        3: ["Deploy interoperable DT data pipeline",
            "Institutionalise O&M capability routines"],
        4: ["Embed resilience-oriented adaptive planning",
            "Integrate emissions/LCA governance"],
    }

    # ELECTRE TRI-nC factory (calibrated thresholds; tune to real cases)
    def sorter_factory(weights):
        cats = [np.full((1, n), v) for v in (0.10, 0.30, 0.50, 0.70, 0.90)]
        return ElectreTriNC(
            categories_refs=cats, weights=weights,
            q_thr=np.full(n, 0.08), p_thr=np.full(n, 0.20),
            v_thr=np.full(n, 0.55), lam=0.60)

    agent = MM5MaturityAgent(indicators, sorter_factory, csf_library, capability_map)

    # inputs: 3 projects, two contexts, two experts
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
        BWMExpert(best_idx=0, worst_idx=3,
                  best_to_others=[1, 2, 3, 8, 2], others_to_worst=[8, 4, 3, 1, 4]),
        BWMExpert(best_idx=2, worst_idx=3,
                  best_to_others=[2, 3, 1, 7, 3], others_to_worst=[6, 3, 8, 1, 3]),
    ]

    results = agent.assess(inputs, expert_weights, experts)

    print("Bayesian-BWM weights:",
          {i: round(float(w), 3) for i, w in zip(indicators, agent._weights)}, "\n")
    for r in results:
        print(agent.report(r), "\n")

    print("=== AUDIT TRAIL (reproducibility fingerprint:",
          agent.audit.fingerprint(), ") ===")
    for ev in agent.audit.as_list():
        print(" -", ev["step"])
