# Bitácora del proyecto — Artículo 3 (BIM–DT MM 5.0)

**Carpeta:** `C:\Users\Schery\Desktop\PASTA DE HOY\files(22)`
**Tema:** Artefacto MM 5.0 — madurez BIM–Digital Twin con q-ROF + Bayesian-BWM + ELECTRE TRI-nC + agente IA explicable.
**Documento principal:** `artigo3_final_completo.docx` (original) → `artigo3_final_completo_REVISADO.docx` (revisado).

> Este archivo es el registro maestro de la carpeta. Cada sesión de trabajo nueva
> debe **añadir una entrada aquí** (sección "Registro de sesiones") y una línea en
> `BITACORA.log`. No borrar entradas anteriores.

---

## 1. Qué se hizo (completado)

### Sesión 2026-06-10 — Verificación integral y artefactos

| Hora | Acción | Archivo(s) |
|---|---|---|
| 10:21 | Recepción de los originales | `artigo3_final_completo.docx`, `mm5_engine.py`, `mm5_agent.py`, `mm5_sensitivity.py` |
| 14:12 | Extracción de texto y figuras del .docx | `article_extracted.txt`, `extracted_media/` (4 PNG) |
| 14:22 | Reescritura del artículo (voz más natural, LaTeX residual corregido, cifras intactas) | `make_revised_docx.py`, `artigo3_final_completo_REVISADO.docx` |
| 14:34–14:36 | Corrida de los 3 scripts + sonda de calibración cruzada + informe de verificación | `out_engine.txt`, `out_agent.txt`, `out_sensitivity.txt`, `out_probe.txt`, `sensitivity_output.json`, **`RESULTADOS_VERIFICACION.md`** |
| 14:47 | Simulación completa: 8 proyectos ETO, 11 expertos, SQLite + Excel (calibración que reproduce Figs. 3–4) | `mm5_simulacion.py`, `mm5_simulacion.db`, `mm5_datos_simulados.xlsx` |
| 15:49 | Figura 1 rehecha como diagrama editable (arquitectura de 5 capas) | `Figura1_arquitectura.drawio` |
| 20:56 | Figura 2 rehecha como diagrama editable (flujo operacional del agente F1–F4) | `Figura2_flujo_agente.drawio` |

**Hallazgos clave de la verificación** (detalle completo en `RESULTADOS_VERIFICACION.md`):
1. Las Figuras 3–4 solo se reproducen con **datos de la demo del engine + umbrales del agent** (q=0.08, p=0.20, v=0.55) — combinación que no existía en ningún script.
2. La demo de `mm5_agent.py` contradice la afirmación central (S5 queda C4: hay compensación).
3. Bug de reconciliación descendente/ascendente en `mm5_engine.py:255` (ascendente degenerado, mensaje de veto siempre impreso, código muerto en `_outranks`).
4. Los números de validación (100%/60%, 95%, 7×C4+1×C3) provienen del motor anterior (MAFE-Tri).
5. Fingerprint de auditoría no reproducible (timestamp dentro del hash).
6. El "Bayesian BWM" es un surrogate, no el modelo de Mohammadi & Rezaei (2020).

### Sesión 2026-06-11 — Figuras 3 y 4 reproducibles

| Acción | Archivo(s) |
|---|---|
| Script único que regenera las Figuras 3 y 4 con la calibración verificada (datos engine + q=0.08, p=0.20, v=0.55, λ=0.65, seed=42). Salida verificada: trayectorias idénticas a la Figura 4 del artículo, pesos idénticos a la 3(b), etiquetas C3 idénticas a la 3(a). | `make_figuras_3_4.py`, `Figura3_perfiles_pesos.png`, `Figura4_sensibilidad_lambda.png` |
| Creación de esta bitácora y del log | `BITACORA.md`, `BITACORA.log` |

**Estado de las 4 figuras del artículo:**
- Figura 1 (arquitectura): ✅ rehecha en draw.io (falta exportar a PNG/PDF e insertar en el .docx)
- Figura 2 (flujo del agente): ✅ rehecha en draw.io (falta exportar e insertar)
- Figura 3 (radar + pesos): ✅ regenerada reproducible (`Figura3_perfiles_pesos.png`)
- Figura 4 (sensibilidad λ): ✅ regenerada reproducible (`Figura4_sensibilidad_lambda.png`)

---

## 2. Qué falta (pendiente, en orden recomendado)

Numeración heredada de las "Acciones recomendadas" de `RESULTADOS_VERIFICACION.md`:

- [x] **R1 (figuras).** Regenerar Figuras 3–4 desde un script único reproducible → hecho (`make_figuras_3_4.py`). **Resta:** unificar también los datos demo y umbrales *dentro* de `mm5_engine.py`, `mm5_agent.py` y `mm5_sensitivity.py` (siguen inconsistentes entre sí).
- [ ] **R2 (bug crítico).** Corregir `ElectreTriNC.assign`: implementar la reconciliación real de TRI-nC, arreglar el procedimiento ascendente degenerado y eliminar el código muerto de `_outranks` (`mm5_engine.py:211,255`).
- [ ] **R3.** Condicionar el mensaje "veto pulled the class down" a que un veto haya actuado de verdad.
- [ ] **R4.** Sacar el timestamp del fingerprint de auditoría en `mm5_agent.py` (usar contador determinista) para que sea reproducible como afirma el §5.5.
- [ ] **R5.** Recalcular los 8 casos reales con el motor corregido y sustituir en el artículo los valores heredados de MAFE-Tri (100%/60%, 95%, 7×C4+1×C3) — o declarar su procedencia.
- [ ] **R6.** Implementar el Bayesian BWM real (Mohammadi & Rezaei 2020) o declarar el surrogate en el texto/material suplementario.
- [ ] **R7 (menores).** Citar o eliminar Zadeh (1965); alinear Figura 1 con las nueve dimensiones del §4.3; explicar la reducción a 5 indicadores en la demo; aclarar "95%" vs "≈0.3 s"; unificar λ por defecto (0.65); verificar referencias Jazairy et al. (2025) y Zhou et al. (2025, in press).
- [ ] **R8 (cierre).** Exportar las Figuras 1–2 de draw.io a PNG/PDF de alta resolución, insertar las 4 figuras nuevas en el .docx revisado y hacer pasada final de coherencia texto-figuras antes de someter.

---

## 3. Inventario de archivos de la carpeta

| Archivo | Tipo | Descripción |
|---|---|---|
| `artigo3_final_completo.docx` | original | Artículo entregado (no tocar) |
| `artigo3_final_completo_REVISADO.docx` | producto | Artículo reescrito (57 párrafos) |
| `make_revised_docx.py` | script | Genera el .docx revisado (re-ejecutable) |
| `mm5_engine.py` / `mm5_agent.py` / `mm5_sensitivity.py` | original | Código del artefacto (con los bugs R2–R4 aún presentes) |
| `mm5_simulacion.py` | script | Simulación 8 proyectos + SQLite + Excel (seed=42) |
| `mm5_simulacion.db` / `mm5_datos_simulados.xlsx` | producto | Datos simulados persistidos |
| `make_figuras_3_4.py` | script | Regenera Figuras 3–4 (calibración verificada) |
| `Figura1_arquitectura.drawio` / `Figura2_flujo_agente.drawio` | producto | Figuras 1–2 editables |
| `Figura3_perfiles_pesos.png` / `Figura4_sensibilidad_lambda.png` | producto | Figuras 3–4 finales, 300 dpi |
| `RESULTADOS_VERIFICACION.md` | informe | Verificación integral código/artículo/figuras |
| `article_extracted.txt`, `extracted_media/`, `out_*.txt`, `sensitivity_output.json` | auxiliar | Insumos y salidas crudas de la verificación |
| `BITACORA.md` / `BITACORA.log` | registro | Este documento y su log |

---

## 4. Registro de sesiones (añadir aquí hacia adelante)

### 2026-06-10
Verificación integral del artefacto y el artículo; informe `RESULTADOS_VERIFICACION.md`; .docx revisado; simulación con BD y Excel; Figuras 1–2 rehechas en draw.io.

### 2026-06-11
Figuras 3–4 regeneradas desde script único reproducible (`make_figuras_3_4.py`), salida verificada contra las figuras del artículo. Creación de `BITACORA.md` y `BITACORA.log`.

<!-- PLANTILLA para nuevas entradas:
### AAAA-MM-DD
Qué se hizo, qué archivos se crearon/modificaron, qué pendiente (R#) se avanzó.
-->
