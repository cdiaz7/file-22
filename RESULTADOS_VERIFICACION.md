# Verificación de código, artículo y figuras — BIM–DT MM 5.0 (Artículo 3)

**Fecha:** 2026-06-10
**Archivos verificados:** `mm5_engine.py`, `mm5_agent.py`, `mm5_sensitivity.py`, `artigo3_final_completo.docx` (4 figuras, 2 tablas)
**Entorno:** Python 3.13 + numpy. Los tres scripts corren sin errores.

---

## Resumen ejecutivo

El código funciona y las fórmulas centrales (q-ROFWA, score, concordancia/discordancia/credibilidad ELECTRE) son correctas, **pero**:

1. **Las Figuras 3–4 no son reproducibles con ningún script entregado tal cual.** Se reproducen exactamente solo combinando los *datos* de la demo de `mm5_engine.py` con los *umbrales* de `mm5_agent.py`/`mm5_sensitivity.py` (q=0.08, p=0.20, v=0.55) — configuración que no existe en ningún archivo.
2. **La demo de `mm5_agent.py` contradice la afirmación central del artículo:** el perfil desbalanceado S5 (O&M=0.318) queda en **C4 Integrated** dentro de la ventana λ=0.60–0.70, es decir, hay compensación. Con v=0.55 el veto casi nunca puede dispararse contra el perfil C4.
3. **El bug de reconciliación descendente/ascendente NO está corregido**, aunque la nota al autor dice que sí. `mm5_engine.py:255` siempre devuelve `descending`; el procedimiento ascendente es degenerado (devolvió C1 en los 156 casos barridos), por lo que el mensaje "non-compensatory veto pulled the class down" se imprime siempre, haya actuado el veto o no. Código muerto en `_outranks` (línea 211, `... if False else ...`).
4. **Los números de validación (100%/60%, 95%, 7×C4+1×C3, 42 CSFs) provienen del motor anterior (MAFE-Tri)**, como reconoce la nota al autor, pero el abstract, §5.2, Tabla 2 y conclusiones los presentan como resultados de este artefacto. Recalcular los 8 casos con el motor corregido antes de someter.
5. **El fingerprint de auditoría no es reproducible:** `AuditEvent.timestamp = time.time()` entra al hash SHA-256, así que cambia en cada ejecución, contradiciendo la docstring ("same inputs+logic → same fingerprint") y el argumento de reproducibilidad del §5.5.
6. **El "Bayesian BWM" implementado es un surrogate** (proyección iterativa por experto + Dirichlet con concentración ad-hoc ×50), no el modelo jerárquico de Mohammadi & Rezaei (2020) que cita el artículo. O se implementa el real o se declara el surrogate.

### Inconsistencias menores
- Restos de LaTeX en el .docx: "μq+νq≤1with q≥1", "(q=1q=1 q=1)" (§3.3); "σ(a,b)\sigma(a,b) σ(a,b)", "λ\lambda λ" (§3.5). → Corregidos en `artigo3_final_completo_REVISADO.docx`.
- **Zadeh (1965)** está en las referencias pero nunca se cita en el texto.
- **Figura 1 vs §4.3:** el texto define nueve dimensiones; la figura muestra seis cajas en Layer 3 (fusiona pares).
- La demo usa **5 indicadores** sin explicar la reducción desde las 9 dimensiones.
- "≈0.3 s" vs "95% de reducción" frente a "multi-day timelines" (Tabla 2): el 95% debe aclararse como reducción del proceso completo, no del cómputo.
- λ por defecto inconsistente: engine demo 0.65, agent demo 0.60, dataclass 0.65.
- Las dos demos usan **datos distintos para los mismos IDs S3/S4/S5** (O&M y Emisiones difieren) — causa raíz del punto 1.
- TRI-nC se promociona por "several reference actions per category" pero las demos usan una sola acción de referencia por categoría.
- Pendientes señalados por la propia nota al autor: verificar Jazairy et al. (2025) Vol 45 No 13 pp 1-27 y el "in press" de Zhou et al. (2025).

### Lo que sí verifica ✓
- Pesos de la Figura 3(b) = salida exacta del código (seed=42): Plan/LC **0.248**, Collab **0.233**, Sys.Int **0.232**, O&M **0.163**, Emis/LCA **0.124**. El §5.2 los reporta correctamente.
- Ventana λ=0.60–0.70 internamente coherente con la Figura 4 (switches en 0.55 y 0.725, fuera de la ventana).
- Claim de ~0.3 s conservador: 3 asignaciones toman ~0.0007 s.
- Salvo Zadeh, todas las referencias se citan en el texto y viceversa; "42 CSFs" y "eight cases" consistentes en todo el documento.
- Restricción μ^q+ν^q≤1 validada en `QROFN.__post_init__`; escala lingüística de 7 puntos respeta la restricción con q=3.

---

## Salida 1 — `mm5_engine.py` (demo: datos "engine", umbrales q=0.05 p=0.15 v=0.35, λ=0.65)

```
q-ROF performance matrix (scores in [0,1]):
[[0.739 0.794 0.441 0.581 0.739]
 [0.581 0.739 0.318 0.462 0.706]
 [0.89  0.927 0.187 0.21  0.739]] 

Bayesian-BWM weights: {'Planning/Lifecycle': 0.248, 'Systems Integration': 0.232, 'Operation&Maintenance': 0.163, 'Emissions/LCA': 0.124, 'Collaboration': 0.233} 

=== Maturity report: S3 ===
Maturity level: C3 Development

Diagnosis:
Project S3 was sorted into C3 Development. The classification is driven by its weakest capabilities [Operation&Maintenance (score=0.441); Emissions/LCA (score=0.581); Planning/Lifecycle (score=0.739)], weighted by expert-derived Bayesian-BWM importance. Reconciliation note: non-compensatory veto pulled the class down: a critical weakness could not be offset by strong indicators.

Prescriptive capability pathway:
  - Develop CSF: Deploy interoperable DT data pipeline
  - Develop CSF: Institutionalise O&M capability routines
  - Prioritise capability uplift in 'Operation&Maintenance' before advancing to C4 Integrated.
  - Prioritise capability uplift in 'Emissions/LCA' before advancing to C4 Integrated.
  - Prioritise capability uplift in 'Planning/Lifecycle' before advancing to C4 Integrated. 

=== Maturity report: S4 ===
Maturity level: C3 Development

Diagnosis:
Project S4 was sorted into C3 Development. The classification is driven by its weakest capabilities [Operation&Maintenance (score=0.318); Emissions/LCA (score=0.462); Planning/Lifecycle (score=0.581)], weighted by expert-derived Bayesian-BWM importance. Reconciliation note: non-compensatory veto pulled the class down: a critical weakness could not be offset by strong indicators.

Prescriptive capability pathway:
  - Develop CSF: Deploy interoperable DT data pipeline
  - Develop CSF: Institutionalise O&M capability routines
  - Prioritise capability uplift in 'Operation&Maintenance' before advancing to C4 Integrated.
  - Prioritise capability uplift in 'Emissions/LCA' before advancing to C4 Integrated.
  - Prioritise capability uplift in 'Planning/Lifecycle' before advancing to C4 Integrated. 

=== Maturity report: S5 ===
Maturity level: C2 Basic

Diagnosis:
Project S5 was sorted into C2 Basic. The classification is driven by its weakest capabilities [Operation&Maintenance (score=0.187); Emissions/LCA (score=0.21); Collaboration (score=0.739)], weighted by expert-derived Bayesian-BWM importance. Reconciliation note: non-compensatory veto pulled the class down: a critical weakness could not be offset by strong indicators.

Prescriptive capability pathway:
  - Develop CSF: Standardise lifecycle data handover
  - Develop CSF: Establish BIM-FM protocol
  - Prioritise capability uplift in 'Operation&Maintenance' before advancing to C3 Development.
  - Prioritise capability uplift in 'Emissions/LCA' before advancing to C3 Development.
  - Prioritise capability uplift in 'Collaboration' before advancing to C3 Development.
```

> **Nota:** aquí S5 → **C2 Basic** (el veto sí muerde con v=0.35). El artículo dice C3 Development. No coincide.

## Salida 2 — `mm5_agent.py` (demo: datos "agent", umbrales q=0.08 p=0.20 v=0.55, λ=0.60)

```
Bayesian-BWM weights: {'Planning/Lifecycle': 0.248, 'Systems Integration': 0.232, 'Operation&Maintenance': 0.163, 'Emissions/LCA': 0.124, 'Collaboration': 0.233} 

================ MATURITY REPORT — S3 ================
Context           : construction
Maturity level    : C3 Development
Reconciliation    : non-compensatory veto pulled the class down: a critical weakness could not be offset by strong indicators
Audit fingerprint : f715f41858c97b32

Diagnosis (F3):
  Project S3 (construction) is assessed at maturity level C3 Development. The decisive factors are the organisation's least-developed capabilities [Operation&Maintenance (0.581); Emissions/LCA (0.581); Planning/Lifecycle (0.739)]. Because the assessment is non-compensatory, these weaknesses cannot be offset by stronger areas and therefore define the next development step.

Binding constraints (non-compensation): Operation&Maintenance, Emissions/LCA

Prescriptive capability pathway (F4):
  [CSF -> C4 Integrated] Deploy interoperable DT data pipeline
  [CSF -> C4 Integrated] Institutionalise O&M capability routines
  [SEIZING] Develop seizing capability in 'Operation&Maintenance' via project delivery routines before advancing to C4 Integrated.
  [SENSING] Develop sensing capability in 'Emissions/LCA' via project delivery routines before advancing to C4 Integrated. 

================ MATURITY REPORT — S4 ================
Context           : construction
Maturity level    : C3 Development
Reconciliation    : non-compensatory veto pulled the class down: a critical weakness could not be offset by strong indicators
Audit fingerprint : 5fd525cb92b841f6

Diagnosis (F3):
  Project S4 (construction) is assessed at maturity level C3 Development. The decisive factors are the organisation's least-developed capabilities [Operation&Maintenance (0.462); Emissions/LCA (0.462); Planning/Lifecycle (0.581)]. Because the assessment is non-compensatory, these weaknesses cannot be offset by stronger areas and therefore define the next development step.

Binding constraints (non-compensation): Planning/Lifecycle, Operation&Maintenance, Emissions/LCA

Prescriptive capability pathway (F4):
  [CSF -> C4 Integrated] Deploy interoperable DT data pipeline
  [CSF -> C4 Integrated] Institutionalise O&M capability routines
  [SENSING] Develop sensing capability in 'Planning/Lifecycle' via project delivery routines before advancing to C4 Integrated.
  [SEIZING] Develop seizing capability in 'Operation&Maintenance' via project delivery routines before advancing to C4 Integrated.
  [SENSING] Develop sensing capability in 'Emissions/LCA' via project delivery routines before advancing to C4 Integrated. 

================ MATURITY REPORT — S5 ================
Context           : maintenance
Maturity level    : C4 Integrated
Reconciliation    : non-compensatory veto pulled the class down: a critical weakness could not be offset by strong indicators
Audit fingerprint : f46ef4a1f574d106

Diagnosis (F3):
  Project S5 (maintenance) is assessed at maturity level C4 Integrated. The decisive factors are the organisation's least-developed capabilities [Operation&Maintenance (0.318); Emissions/LCA (0.346); Collaboration (0.739)]. Because the assessment is non-compensatory, these weaknesses cannot be offset by stronger areas and therefore define the next development step.

Binding constraints (non-compensation): Operation&Maintenance, Emissions/LCA, Collaboration

Prescriptive capability pathway (F4):
  [CSF -> C5 Optimized/Resilient] Embed resilience-oriented adaptive planning
  [CSF -> C5 Optimized/Resilient] Integrate emissions/LCA governance
  [SEIZING] Develop seizing capability in 'Operation&Maintenance' via asset O&M routines before advancing to C5 Optimized/Resilient.
  [SENSING] Develop sensing capability in 'Emissions/LCA' via asset O&M routines before advancing to C5 Optimized/Resilient.
  [RECONFIGURING] Develop reconfiguring capability in 'Collaboration' via asset O&M routines before advancing to C5 Optimized/Resilient. 

=== AUDIT TRAIL (reproducibility fingerprint: facee51052387108 ) ===
 - F1_interpret
 - weighting_bayesian_bwm
 - F3_F4_result
 - F3_F4_result
 - F3_F4_result
 - F2_orchestrate
```

> **Nota:** aquí S5 → **C4 Integrated** pese a O&M=0.318 — compensación, contradice §5.2. Además los tres reportes imprimen "veto pulled the class down" por el bug de reconciliación (desc≠asc siempre, porque ascending siempre devuelve C1).

## Salida 3 — `mm5_sensitivity.py` (barrido λ ∈ [0.50, 0.80], 13 puntos)

```
==================== LAMBDA SENSITIVITY ANALYSIS ====================
Grid: lambda from 0.5 to 0.8 (13 points)

--- Project S3 ---
  Modal class      : C3 Development (stable over 100% of the grid)
  Robustness       : STABLE
  Switching points : none (invariant to lambda)
  Trajectory       : 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3

--- Project S4 ---
  Modal class      : C3 Development (stable over 85% of the grid)
  Robustness       : BORDERLINE
  Switching points : lambda=0.55
  Trajectory       : 0.500:C2 0.525:C2 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3

--- Project S5 ---
  Modal class      : C4 Integrated (stable over 54% of the grid)
  Robustness       : VOLATILE
  Switching points : lambda=0.55, lambda=0.725, lambda=0.8
  Trajectory       : 0.500:C3 0.525:C3 0.550:C4 0.575:C4 0.600:C4 0.625:C4 0.650:C4 0.675:C4 0.700:C4 0.725:C3 0.750:C3 0.775:C3 0.800:C2

[sensitivity_output.json written]
```

> **Nota:** esta salida NO coincide con la Figura 4 del artículo: S5 aparece en C4 dentro de la ventana de estabilidad y se clasifica "VOLATILE" con 3 switches. La Figura 4 muestra S5 en C3 hasta 0.70 y C2 desde 0.725.

## Salida 4 — Sonda de calibración cruzada (¿qué configuración reproduce las figuras?)

```
Pesos Bayesian-BWM (seed=42): {'Plan': 0.248, 'SysInt': 0.232, 'O&M': 0.163, 'Emis': 0.124, 'Collab': 0.233}

### datos-agent + umbrales-agent (q.08 p.20 v.55)  [= mm5_agent.py / mm5_sensitivity.py]
matriz de desempeño: [[0.739, 0.794, 0.581, 0.581, 0.739], [0.581, 0.739, 0.462, 0.462, 0.706], [0.89, 0.927, 0.318, 0.346, 0.739]]
  S3: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S4: 0.500:C2 0.525:C2 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S5: 0.500:C3 0.525:C3 0.550:C4 0.575:C4 0.600:C4 0.625:C4 0.650:C4 0.675:C4 0.700:C4 0.725:C3 0.750:C3 0.775:C3 0.800:C2

### datos-agent + umbrales-engine (q.05 p.15 v.35)
matriz de desempeño: [[0.739, 0.794, 0.581, 0.581, 0.739], [0.581, 0.739, 0.462, 0.462, 0.706], [0.89, 0.927, 0.318, 0.346, 0.739]]
  S3: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S4: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S5: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C2 0.750:C2 0.775:C2 0.800:C2

### datos-engine + umbrales-engine  [= demo mm5_engine.py]
matriz de desempeño: [[0.739, 0.794, 0.441, 0.581, 0.739], [0.581, 0.739, 0.318, 0.462, 0.706], [0.89, 0.927, 0.187, 0.21, 0.739]]
  S3: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S4: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S5: 0.500:C2 0.525:C2 0.550:C2 0.575:C2 0.600:C2 0.625:C2 0.650:C2 0.675:C2 0.700:C2 0.725:C2 0.750:C2 0.775:C2 0.800:C2

### datos-engine + umbrales-agent  [<-- REPRODUCE LAS FIGURAS 3-4]
matriz de desempeño: [[0.739, 0.794, 0.441, 0.581, 0.739], [0.581, 0.739, 0.318, 0.462, 0.706], [0.89, 0.927, 0.187, 0.21, 0.739]]
  S3: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S4: 0.500:C2 0.525:C2 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C3 0.750:C3 0.775:C3 0.800:C3
  S5: 0.500:C3 0.525:C3 0.550:C3 0.575:C3 0.600:C3 0.625:C3 0.650:C3 0.675:C3 0.700:C3 0.725:C2 0.750:C2 0.775:C2 0.800:C2
```

> **Conclusión:** la combinación **datos-engine + umbrales-agent** reproduce exactamente la Figura 4 y es coherente con las etiquetas (C3) y el radar de la Figura 3(a). Esa combinación no existe en ningún script entregado.

---

## Acciones recomendadas antes de someter

1. Unificar datos demo y umbrales en los tres scripts con la configuración que generó las figuras (datos "engine" + q=0.08, p=0.20, v=0.55), y regenerar Figuras 3–4 desde un único script reproducible.
2. Corregir `ElectreTriNC.assign`: implementar la reconciliación real de TRI-nC (o, mínimo, `final = min(descending, ascending)` documentado) y arreglar el procedimiento ascendente degenerado; eliminar el código muerto de `_outranks`.
3. Condicionar el mensaje "veto pulled the class down" a que un veto haya actuado realmente.
4. Excluir timestamps del fingerprint de auditoría (o usar contador determinista).
5. Recalcular los 8 casos reales con el motor corregido y sustituir los valores 100%/60%, 95%, 7×C4+1×C3 (o declarar su procedencia MAFE-Tri).
6. Implementar el Bayesian BWM real o describir el surrogate en el texto/material suplementario.
7. Citar o eliminar Zadeh (1965); alinear Figura 1 con las nueve dimensiones; explicar los 5 indicadores de la demo; aclarar el 95% vs 0.3 s.

## Archivos generados

| Archivo | Contenido |
|---|---|
| `RESULTADOS_VERIFICACION.md` | Este informe |
| `artigo3_final_completo_REVISADO.docx` | Artículo reescrito (57 párrafos; voz más natural, registro formal intacto; cifras y citas sin tocar; LaTeX residual corregido) |
| `out_engine.txt`, `out_agent.txt`, `out_sensitivity.txt`, `out_probe.txt` | Salidas crudas de las corridas |
| `sensitivity_output.json` | Salida JSON del barrido de λ |
| `article_extracted.txt` | Texto plano extraído del .docx original |
| `extracted_media/` | Las 4 figuras del .docx en PNG |
| `make_revised_docx.py` | Script que genera el .docx revisado (editable y re-ejecutable) |
