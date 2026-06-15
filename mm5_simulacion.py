# -*- coding: utf-8 -*-
"""
MM 5.0 — SIMULACIÓN COMPLETA CON BASE DE DATOS Y EXPORTACIÓN A EXCEL
====================================================================
1. Genera datos simulados (seed=42, reproducible): 8 proyectos ETO
   (6 construcción, 2 mantenimiento), 11 expertos evaluadores en escala
   lingüística de 7 puntos, 5 indicadores ETO-enfatizados.
2. Guarda los datos crudos en una base SQLite (mm5_simulacion.db).
3. Roda el modelo completo: q-ROF -> Bayesian-BWM -> ELECTRE TRI-nC -> agente.
4. Barrido de sensibilidad lambda en [0.50, 0.80].
5. Exporta TODO a Excel (mm5_datos_simulados.xlsx), una hoja por etapa.

Calibración: la que reproduce las Figuras 3-4 del artículo
(q=0.08, p=0.20, v=0.55, lambda=0.65; perfiles de referencia 0.10..0.90).
"""
import sqlite3
import numpy as np
import pandas as pd

from mm5_engine import LINGUISTIC_SCALE, ElectreTriNC, CATEGORY_LABELS
from mm5_agent import MM5MaturityAgent, AssessmentInput, BWMExpert
from mm5_sensitivity import lambda_sensitivity

SEED = 42
rng = np.random.default_rng(SEED)

INDICATORS = ["Planning/Lifecycle", "Systems Integration",
              "Operation&Maintenance", "Emissions/LCA", "Collaboration"]
N = len(INDICATORS)
TERMS = ["VL", "L", "ML", "M", "MH", "H", "VH"]  # índice 0..6

# ----------------------------------------------------------------------
# 1. DATOS SIMULADOS: 8 proyectos con perfiles-objetivo deliberados
#    (valores = índice base en la escala de 7 puntos, por indicador)
# ----------------------------------------------------------------------
PROJECT_PROFILES = {
    #        Plan SysInt O&M Emis Collab   contexto        descripción del perfil
    "P1": ([5, 5, 4, 4, 5], "construction", "Alta madurez balanceada"),
    "P2": ([5, 6, 4, 3, 5], "construction", "Alta madurez, emisiones rezagadas"),
    "P3": ([4, 5, 3, 3, 4], "construction", "Madurez media-alta balanceada"),
    "P4": ([3, 4, 2, 2, 4], "construction", "Madurez media, O&M/LCA débiles"),
    "P5": ([6, 6, 1, 1, 4], "maintenance",  "DESBALANCEADO: tecnología casi máxima, O&M/LCA muy débiles (prueba de no-compensación)"),
    "P6": ([3, 3, 2, 2, 3], "construction", "Madurez media-baja"),
    "P7": ([1, 2, 1, 1, 2], "construction", "Baja madurez general"),
    "P8": ([4, 4, 3, 2, 3], "maintenance",  "Madurez media, mantenimiento"),
}

# pesos de los 11 evaluadores en q-ROFWA (por seniority/experiencia; suman 1.0)
EXPERT_WEIGHTS = [0.14, 0.12, 0.11, 0.10, 0.10, 0.09, 0.09, 0.08, 0.06, 0.06, 0.05]
N_EXPERTS = len(EXPERT_WEIGHTS)


def simulate_terms(base_idx: int) -> list:
    """Cada experto opina alrededor del nivel base: desvío -1/0/+1
    con prob. [0.2, 0.6, 0.2], recortado a [0, 6]."""
    out = []
    for _ in range(N_EXPERTS):
        delta = rng.choice([-1, 0, 1], p=[0.2, 0.6, 0.2])
        out.append(TERMS[int(np.clip(base_idx + delta, 0, 6))])
    return out


assessments = []     # filas largas: proyecto, contexto, indicador, experto, término
inputs = []          # AssessmentInput para el agente
for pid, (profile, ctx, desc) in PROJECT_PROFILES.items():
    responses = {}
    for ind, base in zip(INDICATORS, profile):
        terms = simulate_terms(base)
        responses[ind] = terms
        for e, t in enumerate(terms, start=1):
            assessments.append({"proyecto": pid, "contexto": ctx,
                                "indicador": ind, "experto": f"E{e}",
                                "termino": t,
                                "score_individual": round(LINGUISTIC_SCALE[t].score(), 4)})
    inputs.append(AssessmentInput(pid, ctx, responses))

# ----------------------------------------------------------------------
# 2. PREFERENCIAS BWM DE LOS 11 EXPERTOS (mejor/peor criterio, vectores 1-9)
#    Heterogéneos: la mayoría prioriza Planning/Collab/SysInt; Emisiones/LCA
#    suele ser el peor criterio, con disidentes que penalizan O&M.
# ----------------------------------------------------------------------
BWM_EXPERTS = [
    BWMExpert(best_idx=0, worst_idx=3,
              best_to_others=[1, 2, 3, 8, 2], others_to_worst=[8, 4, 3, 1, 4]),
    BWMExpert(best_idx=2, worst_idx=3,
              best_to_others=[2, 3, 1, 7, 3], others_to_worst=[6, 3, 8, 1, 3]),
    BWMExpert(best_idx=4, worst_idx=3,
              best_to_others=[2, 2, 4, 8, 1], others_to_worst=[5, 4, 2, 1, 7]),
    BWMExpert(best_idx=0, worst_idx=3,
              best_to_others=[1, 3, 4, 9, 2], others_to_worst=[9, 4, 3, 1, 5]),
    BWMExpert(best_idx=1, worst_idx=3,
              best_to_others=[2, 1, 3, 7, 2], others_to_worst=[5, 7, 3, 1, 4]),
    BWMExpert(best_idx=4, worst_idx=2,
              best_to_others=[3, 2, 6, 4, 1], others_to_worst=[3, 4, 1, 2, 6]),
    BWMExpert(best_idx=0, worst_idx=3,
              best_to_others=[1, 2, 2, 6, 3], others_to_worst=[6, 4, 4, 1, 3]),
    BWMExpert(best_idx=1, worst_idx=3,
              best_to_others=[3, 1, 4, 8, 2], others_to_worst=[4, 8, 3, 1, 5]),
    BWMExpert(best_idx=4, worst_idx=3,
              best_to_others=[2, 3, 3, 7, 1], others_to_worst=[5, 3, 4, 1, 7]),
    BWMExpert(best_idx=0, worst_idx=2,
              best_to_others=[1, 3, 7, 5, 2], others_to_worst=[7, 3, 1, 2, 4]),
    BWMExpert(best_idx=2, worst_idx=3,
              best_to_others=[3, 2, 1, 8, 3], others_to_worst=[4, 4, 8, 1, 4]),
]

# ----------------------------------------------------------------------
# 3. CALIBRACIÓN DEL MOTOR (la que reproduce las Figuras 3-4)
# ----------------------------------------------------------------------
CATS = [np.full((1, N), v) for v in (0.10, 0.30, 0.50, 0.70, 0.90)]
Q, P, V, LAM = 0.08, 0.20, 0.55, 0.65

def sorter_factory(weights):
    return ElectreTriNC(categories_refs=CATS, weights=weights,
                        q_thr=np.full(N, Q), p_thr=np.full(N, P),
                        v_thr=np.full(N, V), lam=LAM)

capability_map = {"Planning/Lifecycle": "sensing",
                  "Systems Integration": "reconfiguring",
                  "Operation&Maintenance": "seizing",
                  "Emissions/LCA": "sensing",
                  "Collaboration": "reconfiguring"}
csf_library = {
    2: ["Standardise lifecycle data handover", "Establish BIM-FM protocol"],
    3: ["Deploy interoperable DT data pipeline",
        "Institutionalise O&M capability routines"],
    4: ["Embed resilience-oriented adaptive planning",
        "Integrate emissions/LCA governance"],
}

# ----------------------------------------------------------------------
# 4. RODAR EL MODELO COMPLETO
# ----------------------------------------------------------------------
agent = MM5MaturityAgent(INDICATORS, sorter_factory, csf_library, capability_map)
results = agent.assess(inputs, EXPERT_WEIGHTS, BWM_EXPERTS)
perf = agent.interpret(inputs, EXPERT_WEIGHTS)      # matriz q-ROF agregada
weights = agent._weights
credal = agent._credal

# 5. Sensibilidad lambda
sorter_params = {"cats": CATS, "q": np.full(N, Q), "p": np.full(N, P), "v": np.full(N, V)}
sens = lambda_sensitivity(INDICATORS, sorter_params, csf_library, capability_map,
                          inputs, EXPERT_WEIGHTS, BWM_EXPERTS,
                          lam_min=0.50, lam_max=0.80, step=0.025)

# ----------------------------------------------------------------------
# 6. BASE DE DATOS SQLITE
# ----------------------------------------------------------------------
DB = "mm5_simulacion.db"
con = sqlite3.connect(DB)
cur = con.cursor()
cur.executescript("""
DROP TABLE IF EXISTS proyectos;
DROP TABLE IF EXISTS escala_linguistica;
DROP TABLE IF EXISTS evaluaciones;
DROP TABLE IF EXISTS bwm_preferencias;
DROP TABLE IF EXISTS pesos;
DROP TABLE IF EXISTS resultados;
DROP TABLE IF EXISTS sensibilidad;
CREATE TABLE proyectos (id TEXT PRIMARY KEY, contexto TEXT, perfil TEXT);
CREATE TABLE escala_linguistica (termino TEXT PRIMARY KEY, mu REAL, nu REAL, q INTEGER, score REAL);
CREATE TABLE evaluaciones (proyecto TEXT, indicador TEXT, experto TEXT, termino TEXT, score_individual REAL);
CREATE TABLE bwm_preferencias (experto TEXT, mejor_criterio TEXT, peor_criterio TEXT,
                               mejor_a_otros TEXT, otros_a_peor TEXT);
CREATE TABLE pesos (indicador TEXT PRIMARY KEY, peso REAL);
CREATE TABLE resultados (proyecto TEXT PRIMARY KEY, contexto TEXT, categoria INTEGER,
                         etiqueta TEXT, descendente INTEGER, ascendente INTEGER,
                         indicadores_vinculantes TEXT, mas_debiles TEXT, huella_auditoria TEXT);
CREATE TABLE sensibilidad (proyecto TEXT, lam REAL, categoria INTEGER, etiqueta TEXT);
""")
for pid, (profile, ctx, desc) in PROJECT_PROFILES.items():
    cur.execute("INSERT INTO proyectos VALUES (?,?,?)", (pid, ctx, desc))
for t in TERMS:
    n = LINGUISTIC_SCALE[t]
    cur.execute("INSERT INTO escala_linguistica VALUES (?,?,?,?,?)",
                (t, n.mu, n.nu, n.q, round(n.score(), 4)))
for row in assessments:
    cur.execute("INSERT INTO evaluaciones VALUES (?,?,?,?,?)",
                (row["proyecto"], row["indicador"], row["experto"],
                 row["termino"], row["score_individual"]))
for i, e in enumerate(BWM_EXPERTS, start=1):
    cur.execute("INSERT INTO bwm_preferencias VALUES (?,?,?,?,?)",
                (f"E{i}", INDICATORS[e.best_idx], INDICATORS[e.worst_idx],
                 str(list(e.best_to_others)), str(list(e.others_to_worst))))
for ind, w in zip(INDICATORS, weights):
    cur.execute("INSERT INTO pesos VALUES (?,?)", (ind, round(float(w), 4)))
for r in results:
    cur.execute("INSERT INTO resultados VALUES (?,?,?,?,?,?,?,?,?)",
                (r.project_id, r.context, r.category, r.category_label,
                 r.descending, r.ascending, ", ".join(r.binding_constraints),
                 "; ".join(f"{n} ({s})" for n, s in r.weakest_indicators),
                 r.audit_fingerprint))
for pid, srow in sens.items():
    for lam, c in zip(srow.lambdas, srow.categories):
        cur.execute("INSERT INTO sensibilidad VALUES (?,?,?,?)",
                    (pid, lam, c, CATEGORY_LABELS[c]))
con.commit()
con.close()
print(f"[OK] Base de datos SQLite escrita: {DB}")

# ----------------------------------------------------------------------
# 7. EXPORTACIÓN A EXCEL
# ----------------------------------------------------------------------
XLSX = "mm5_datos_simulados.xlsx"

df_leeme = pd.DataFrame({"Hoja": [
    "Proyectos", "Escala_Linguistica", "Evaluaciones_Simuladas",
    "Matriz_Desempeno_qROF", "BWM_Preferencias", "Pesos_y_Credal",
    "Resultados_Clasificacion", "Rutas_Prescriptivas", "Sensibilidad_Lambda"],
    "Contenido": [
    "Los 8 proyectos simulados, su contexto (construcción/mantenimiento) y el perfil-objetivo de diseño",
    "Escala lingüística de 7 puntos -> números q-ROF (mu, nu, q=3) y su score defuzzificado",
    "Datos crudos simulados: juicio lingüístico de cada experto (E1-E11) por proyecto e indicador (seed=42)",
    "Matriz de desempeño agregada vía q-ROFWA con los pesos de los 11 expertos (entrada a ELECTRE)",
    "Juicios Best-Worst de los 11 expertos (mejor/peor criterio y vectores de preferencia 1-9)",
    "Pesos Bayesian-BWM agregados y matriz credal P(criterio fila > criterio columna)",
    "Clasificación ELECTRE TRI-nC por proyecto a lambda=0.65: categoría, procedimientos desc/asc, restricciones vinculantes",
    "Ruta prescriptiva del agente (F4): CSFs del siguiente nivel + capacidades dinámicas a desarrollar",
    "Categoría asignada por proyecto al variar lambda en [0.50, 0.80] (13 puntos), clase modal y robustez"],
})

df_proj = pd.DataFrame([{"Proyecto": pid, "Contexto": ctx, "Perfil de diseño": desc,
                         **{f"Base {ind}": TERMS[b] for ind, b in zip(INDICATORS, prof)}}
                        for pid, (prof, ctx, desc) in PROJECT_PROFILES.items()])

df_scale = pd.DataFrame([{"Término": t, "Significado": sig,
                          "mu": LINGUISTIC_SCALE[t].mu, "nu": LINGUISTIC_SCALE[t].nu,
                          "q": LINGUISTIC_SCALE[t].q,
                          "Score [0,1]": round(LINGUISTIC_SCALE[t].score(), 4)}
                         for t, sig in zip(TERMS, ["Muy Bajo", "Bajo", "Medio-Bajo", "Medio",
                                                   "Medio-Alto", "Alto", "Muy Alto"])])

df_assess = pd.DataFrame(assessments)
df_assess_wide = (df_assess.pivot_table(index=["proyecto", "contexto", "indicador"],
                                        columns="experto", values="termino", aggfunc="first")
                  .reset_index().rename_axis(None, axis=1))
# orden natural E1..E11 (el pivot ordena alfabéticamente: E1, E10, E11, E2, ...)
df_assess_wide = df_assess_wide[["proyecto", "contexto", "indicador"]
                                + [f"E{i}" for i in range(1, N_EXPERTS + 1)]]

df_perf = pd.DataFrame(np.round(perf, 4), columns=INDICATORS,
                       index=[i.project_id for i in inputs]).reset_index(names="Proyecto")

df_bwm = pd.DataFrame([{"Experto": f"E{i}",
                        "Mejor criterio": INDICATORS[e.best_idx],
                        "Peor criterio": INDICATORS[e.worst_idx],
                        **{f"Mejor->{ind}": v for ind, v in zip(INDICATORS, e.best_to_others)},
                        **{f"{ind}->Peor": v for ind, v in zip(INDICATORS, e.others_to_worst)}}
                       for i, e in enumerate(BWM_EXPERTS, start=1)])

df_w = pd.DataFrame({"Indicador": INDICATORS, "Peso Bayesian-BWM": np.round(weights, 4)})
df_credal = pd.DataFrame(np.round(credal, 3), columns=INDICATORS, index=INDICATORS)\
    .reset_index(names="P(fila>columna)")

df_res = pd.DataFrame([{
    "Proyecto": r.project_id, "Contexto": r.context,
    "Categoría": r.category_label,
    "Procedimiento descendente": f"C{r.descending+1}",
    "Procedimiento ascendente": f"C{r.ascending+1}",
    "Indicadores vinculantes (bloquean ascenso)": ", ".join(r.binding_constraints) or "ninguno",
    "3 más débiles (score)": "; ".join(f"{n} ({s})" for n, s in r.weakest_indicators),
    "Huella de auditoría": r.audit_fingerprint,
    **{f"Score {ind}": r.indicator_scores[ind] for ind in INDICATORS},
} for r in results])

df_path = pd.DataFrame([{"Proyecto": r.project_id, "Paso": j + 1,
                         "Tipo": step["type"],
                         "Capacidad dinámica": step.get("dynamic_capability", "—"),
                         "Acción": step["action"]}
                        for r in results
                        for j, step in enumerate(r.prescriptive_pathway)])

sens_rows = []
for pid, srow in sens.items():
    row = {"Proyecto": pid}
    row.update({f"λ={lam:.3f}": f"C{c+1}" for lam, c in zip(srow.lambdas, srow.categories)})
    row["Clase modal"] = srow.modal_label
    row["% grid en modal"] = f"{srow.modal_share*100:.0f}%"
    row["Robustez"] = srow.robustness
    row["Puntos de cambio"] = ", ".join(str(x) for x in srow.switch_points) or "ninguno"
    sens_rows.append(row)
df_sens = pd.DataFrame(sens_rows)

with pd.ExcelWriter(XLSX, engine="openpyxl") as xw:
    df_leeme.to_excel(xw, "LEEME", index=False)
    df_proj.to_excel(xw, "Proyectos", index=False)
    df_scale.to_excel(xw, "Escala_Linguistica", index=False)
    df_assess_wide.to_excel(xw, "Evaluaciones_Simuladas", index=False)
    df_perf.to_excel(xw, "Matriz_Desempeno_qROF", index=False)
    df_bwm.to_excel(xw, "BWM_Preferencias", index=False)
    df_w.to_excel(xw, "Pesos_y_Credal", index=False, startrow=0)
    df_credal.to_excel(xw, "Pesos_y_Credal", index=False, startrow=len(df_w) + 3)
    df_res.to_excel(xw, "Resultados_Clasificacion", index=False)
    df_path.to_excel(xw, "Rutas_Prescriptivas", index=False)
    df_sens.to_excel(xw, "Sensibilidad_Lambda", index=False)

# formato: encabezados en negrita + anchos de columna razonables
from openpyxl import load_workbook
from openpyxl.styles import Font
wb = load_workbook(XLSX)
for ws in wb.worksheets:
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for col in ws.columns:
        width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(width + 2, 9), 60)
wb.save(XLSX)
print(f"[OK] Excel escrito: {XLSX}")

# ----------------------------------------------------------------------
# 8. RESUMEN EN CONSOLA
# ----------------------------------------------------------------------
print("\nPesos Bayesian-BWM:", {i: round(float(w), 3) for i, w in zip(INDICATORS, weights)})
print(f"\nClasificación a lambda={LAM}:")
for r in results:
    print(f"  {r.project_id} ({r.context:12s}) -> {r.category_label:25s} "
          f"vinculantes: {', '.join(r.binding_constraints) or 'ninguno'}")
print("\nRobustez (barrido lambda 0.50-0.80):")
for pid, srow in sens.items():
    print(f"  {pid}: modal={srow.modal_label:25s} {srow.robustness.upper():10s} "
          f"cambios en: {srow.switch_points or 'ninguno'}")
