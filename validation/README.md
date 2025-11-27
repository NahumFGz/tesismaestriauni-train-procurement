# Métricas de Validación para Text-to-SQL

Este directorio contiene la implementación de métricas de evaluación para sistemas de Text-to-SQL, específicamente **EX (Exact Match)** y **FLEX (Flexible Exact Match)**.

## 📋 Índice

- [Descripción General](#descripción-general)
- [Métrica EX (Exact Match)](#métrica-ex-exact-match)
- [Métrica FLEX (Flexible Exact Match)](#métrica-flex-flexible-exact-match)
- [Estructura de Archivos](#estructura-de-archivos)
- [Uso](#uso)
- [Interpretación de Reportes](#interpretación-de-reportes)
- [Referencias](#referencias)

## 📖 Descripción General

Las métricas implementadas evalúan la calidad de las respuestas generadas por diferentes agentes de Text-to-SQL comparándolas con respuestas esperadas (ground truth). Cada métrica tiene características específicas que las hacen útiles en diferentes contextos de evaluación.

## 🎯 Métrica EX (Exact Match)

### Definición

**Exact Match (EX)** es una métrica binaria que evalúa si la respuesta generada coincide **exactamente** con la respuesta esperada.

### Fórmula

```
EX(y_pred, y_true) = {
    1, si y_pred ≡ y_true (coincidencia exacta)
    0, si y_pred ≢ y_true (cualquier diferencia)
}
```

Donde:

- `y_pred`: Respuesta predicha por el agente
- `y_true`: Respuesta esperada (ground truth)
- `≡`: Equivalencia estricta (literal)

### Características de Implementación

- **Comparación estrictamente literal**
- **Respeta el orden exacto** de filas y columnas
- **No aplica normalizaciones** ni transformaciones
- **Sensible al formato**: espacios, capitalización, orden de elementos

### Rango de Valores

- **Rango**: `{0, 1}` (valores discretos)
- **0**: No hay coincidencia exacta
- **1**: Coincidencia exacta completa

### Ventajas y Limitaciones

**✅ Ventajas:**

- Métrica estándar en benchmarks de Text-to-SQL
- Evaluación objetiva y reproducible
- Fácil interpretación

**❌ Limitaciones:**

- Muy restrictiva (no considera equivalencia semántica)
- Penaliza diferencias menores irrelevantes
- No refleja utilidad práctica de respuestas parcialmente correctas

### Fuentes

- Yu et al. (2018). "Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task"
- Rajpurkar et al. (2016). "SQuAD: 100,000+ Questions for Machine Comprehension of Text"

## 🔄 Métrica FLEX (Flexible Exact Match)

### Definición

**Flexible Exact Match (FLEX)** es una métrica continua que evalúa el grado de similitud semántica entre respuestas, permitiendo variaciones menores que no afectan el significado.

### Fórmula

```
FLEX(y_pred, y_true) = w₁ × sim_rows(y_pred, y_true) +
                       w₂ × sim_cols(y_pred, y_true) +
                       w₃ × sim_struct(y_pred, y_true)
```

Donde:

- `w₁ = 0.6` (peso para similitud de filas)
- `w₂ = 0.2` (peso para similitud de columnas)
- `w₃ = 0.2` (peso para similitud estructural)

#### Componentes de Similitud

**1. Similitud de Filas (`sim_rows`):**

```
sim_rows = Jaccard(normalize(rows_pred), normalize(rows_true))
```

**2. Similitud de Columnas (`sim_cols`):**

```
sim_cols = Jaccard(normalize(cols_pred), normalize(cols_true))
```

**3. Similitud Estructural (`sim_struct`):**

```
sim_struct = (sim_row_count + sim_col_count) / 2
```

#### Similitud de Jaccard

```
Jaccard(A, B) = |A ∩ B| / |A ∪ B|
```

### Características de Implementación

- **Puntuación continua** entre 0 y 1
- **Normalización inteligente** de strings y números
- **Orden flexible** de filas (usando conjuntos)
- **Tolerancia numérica** para valores flotantes
- **Similitud parcial** para respuestas incompletas

### Normalizaciones Aplicadas

1. **Strings:**

   - Conversión a minúsculas
   - Eliminación de espacios múltiples
   - Remoción de caracteres especiales irrelevantes

2. **Números:**

   - Normalización de formatos decimales
   - Tolerancia para diferencias menores (< 0.0001)
   - Similitud gradual para números cercanos

3. **Estructural:**
   - Reordenamiento de filas para comparación por conjuntos
   - Comparación elemento por elemento con pesos

### Rango de Valores

- **Rango**: `[0.0, 1.0]` (valores continuos)
- **0.0**: Sin similitud
- **1.0**: Equivalencia semántica completa
- **Valores intermedios**: Grado de similitud parcial

### Umbrales de Interpretación

- **≥ 1.0**: Respuesta perfecta
- **≥ 0.8**: Respuesta buena (alta calidad)
- **≥ 0.5**: Respuesta aceptable (calidad media)
- **< 0.5**: Respuesta deficiente

### Ventajas y Limitaciones

**✅ Ventajas:**

- Evaluación más realista y práctica
- Considera equivalencia semántica
- Proporciona información granular
- Útil para respuestas parcialmente correctas

**❌ Limitaciones:**

- Más compleja de interpretar
- Requiere definición de pesos y umbrales
- Puede ser menos objetiva que EX

### Fuentes

- Berant et al. (2013). "Semantic Parsing on Freebase from Question-Answer Pairs"
- Pasupat & Liang (2015). "Compositional Semantic Parsing on Semi-Structured Tables"

## 📁 Estructura de Archivos

```
validation_bootstrap/
├── README.md                    # Este archivo
├── ex_validation.py            # Implementación de EX
├── flex_validation.py          # Implementación de FLEX
├── queries/
│   └── basic/                  # Datos de entrada (50 archivos JSON)
└── val_simple/
    └── basic/                  # Reportes de salida
        ├── ex_our_agent.json
        ├── ex_baseline_template.json
        ├── ex_baseline_agent_simple.json
        ├── flex_our_agent.json
        ├── flex_baseline_template.json
        └── flex_baseline_agent_simple.json
```

## 🚀 Uso

### Ejecutar Validación EX

```bash
cd validation_bootstrap
python ex_validation.py
```

### Ejecutar Validación FLEX

```bash
cd validation_bootstrap
python flex_validation.py
```

### Requisitos

- Python 3.7+
- Bibliotecas estándar: `json`, `pathlib`, `difflib`, `collections`, `decimal`

## 📊 Interpretación de Reportes

### Formato de Reporte EX

```json
{
  "agent": "our_agent",
  "metric": "EX",
  "total_questions": 50,
  "correct_answers": 14,
  "accuracy": 0.28,
  "description": "Exact Match - comparación estrictamente literal",
  "results": [
    {
      "question_id": "basic_1",
      "file": "001_basic_unified_comparison.json",
      "question": "¿Cuál es el nombre del proveedor...?",
      "ex_score": 1
    }
  ]
}
```

**Campos principales:**

- `accuracy`: Proporción de respuestas exactas (0-1)
- `correct_answers`: Número de respuestas con EX = 1
- `ex_score`: 1 (correcto) o 0 (incorrecto) por pregunta

### Formato de Reporte FLEX

```json
{
  "agent": "our_agent",
  "metric": "FLEX",
  "total_questions": 50,
  "mean_flex_score": 0.8295,
  "perfect_answers": 18,
  "perfect_rate": 0.36,
  "good_answers": 33,
  "good_rate": 0.66,
  "acceptable_answers": 48,
  "acceptable_rate": 0.96,
  "description": "Flexible Exact Match - puntuación continua...",
  "thresholds": {
    "perfect": 1.0,
    "good": 0.8,
    "acceptable": 0.5
  },
  "results": [
    {
      "question_id": "basic_1",
      "file": "001_basic_unified_comparison.json",
      "question": "¿Cuál es el nombre del proveedor...?",
      "flex_score": 0.8567
    }
  ]
}
```

**Campos principales:**

- `mean_flex_score`: Puntuación FLEX promedio (0-1)
- `perfect_rate`: Proporción de respuestas perfectas (FLEX = 1.0)
- `good_rate`: Proporción de respuestas buenas (FLEX ≥ 0.8)
- `acceptable_rate`: Proporción de respuestas aceptables (FLEX ≥ 0.5)
- `flex_score`: Puntuación continua (0-1) por pregunta

### Comparación de Métricas

| Aspecto                | EX                   | FLEX                 |
| ---------------------- | -------------------- | -------------------- |
| **Tipo de puntuación** | Binaria (0/1)        | Continua (0.0-1.0)   |
| **Interpretación**     | Exacta/Incorrecta    | Grado de similitud   |
| **Sensibilidad**       | Muy alta             | Moderada             |
| **Utilidad práctica**  | Evaluación estricta  | Evaluación realista  |
| **Casos de uso**       | Benchmarks oficiales | Desarrollo iterativo |

## 📈 Ejemplos de Interpretación

### Resultados Típicos

**Agente de Alta Calidad:**

- EX: 0.35 (35% respuestas exactas)
- FLEX: 0.82 (82% similitud promedio)
- Interpretación: Buena comprensión semántica con diferencias menores de formato

**Agente de Baja Calidad:**

- EX: 0.10 (10% respuestas exactas)
- FLEX: 0.25 (25% similitud promedio)
- Interpretación: Problemas fundamentales de comprensión

### Análisis de Discrepancias

Si `FLEX >> EX`, el agente:

- Comprende bien las consultas semánticamente
- Tiene problemas de formato/sintaxis menores
- Beneficiaría de post-procesamiento

Si `FLEX ≈ EX`, el agente:

- Tiene errores fundamentales
- No se beneficia de flexibilidad adicional
- Requiere mejoras arquitecturales

## 📚 Referencias

1. **Yu, T., Zhang, R., Yang, K., Yasunaga, M., Wang, D., Li, Z., ... & Radev, D. (2018).** "Spider: A large-scale human-labeled dataset for complex and cross-domain semantic parsing and text-to-sql task." _EMNLP 2018_.

2. **Rajpurkar, P., Zhang, J., Lopyrev, K., & Liang, P. (2016).** "SQuAD: 100,000+ questions for machine comprehension of text." _EMNLP 2016_.

3. **Berant, J., Chou, A., Frostig, R., & Liang, P. (2013).** "Semantic parsing on freebase from question-answer pairs." _EMNLP 2013_.

4. **Pasupat, P., & Liang, P. (2015).** "Compositional semantic parsing on semi-structured tables." _ACL 2015_.

5. **Zhong, V., Xiong, C., & Socher, R. (2017).** "Seq2SQL: Generating structured queries from natural language using reinforcement learning." _CoRR abs/1709.00103_.

## 🔧 Configuración Avanzada

### Modificar Pesos FLEX

Para ajustar los pesos de los componentes FLEX, edita las líneas en `flex_validation.py`:

```python
# Similitud de filas (peso: 0.6)
similarities.append(("rows", rows_sim, 0.6))

# Similitud de columnas (peso: 0.2)
similarities.append(("columns", col_sim, 0.2))

# Similitud estructural (peso: 0.2)
similarities.append(("structure", count_sim, 0.2))
```

### Modificar Umbrales FLEX

Para cambiar los umbrales de interpretación:

```python
# Respuestas buenas (FLEX >= 0.8)
good_answers = sum(1 for score in flex_scores if score >= 0.8)

# Respuestas aceptables (FLEX >= 0.5)
acceptable_answers = sum(1 for score in flex_scores if score >= 0.5)
```

---

**Autor**: Sistema de Validación Text-to-SQL  
**Fecha**: Septiembre 2025  
**Versión**: 1.0
