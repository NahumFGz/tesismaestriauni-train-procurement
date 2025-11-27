# Categorización de Preguntas por Dificultad

Basado en el análisis del archivo `baseline_templates.py`, este documento categoriza los tipos de preguntas que se pueden hacer sobre contratos públicos y datos de proveedores según su nivel de dificultad.

## 🟢 PREGUNTAS FÁCILES

_Consultas directas con filtros simples y respuestas únicas_

### Por RUC del Proveedor

- ¿Cuál es el nombre del proveedor con RUC 20123456789?
- ¿Cuál es el monto girado del RUC 20987654321?
- ¿Qué tipo de empresa es el RUC 20456789123?
- ¿Cuál es la fecha de inicio de actividades del RUC 20789123456?
- ¿Cuál es el tipo de contribuyente del RUC 20555666777?

### Por Nombre del Proveedor

- ¿Cuál es el RUC de "Constructora ABC SAC"?
- ¿Cuál es el tipo de contribuyente de "Servicios XYZ EIRL"?
- ¿Cuál es el monto girado de "Empresa DEF SA"?
- ¿Cuál es la fecha de inicio de actividades de "Proveedor GHI"?

### Consultas Básicas de Contratos

- Lista los contratos de "Proveedor ABC" en 2023
- ¿Cuántos contratos tiene "Empresa XYZ" en 2022?
- ¿Cuál es la moneda más frecuente en los contratos de "Proveedor DEF"?
- Contratos del RUC 20123456789 en 2023

### Características de Preguntas Fáciles

- Una sola tabla
- Filtros simples (WHERE con =, ILIKE)
- Sin agregaciones o agregaciones básicas (COUNT, SUM)
- Respuesta directa y específica

---

## 🟡 PREGUNTAS INTERMEDIAS

_Consultas con agregaciones, filtros múltiples y análisis comparativos_

### Análisis de Montos y Agregaciones

- ¿Cuánto adjudicó "Constructora ABC" entre 2020 y 2023?
- ¿Cuáles son los top 10 proveedores por monto total en 2022?
- ¿Qué entidades contrataron más proveedores en 2023?
- Monto total adjudicado por "Empresa XYZ" en 2023

### Análisis por Entidades

- ¿Qué proveedores trabajan exclusivamente con el "Ministerio de Salud"?
- ¿Cuáles son los principales contratistas del "Gobierno Regional de Lima"?
- Lista las entidades que más contratos adjudicaron en 2023
- Top 20 proveedores del "Ministerio de Educación" en 2022

### Análisis Temporal

- ¿Cuáles son los contratos de "Empresa XYZ" por trimestre en 2023?
- ¿Qué tipos de contrato maneja "Proveedor ABC" en 2022?
- Contratos en dólares de "Constructora DEF" en 2023
- Lista de 15 contratos de "Empresa GHI" en 2021

### Análisis de Tipos y Categorías

- ¿Qué tipos de contrato maneja "Proveedor ABC"?
- Entidades contratantes de "Empresa XYZ" en 2023
- Estadísticas de monedas utilizadas por "Constructora DEF"

### Información Completa

- Perfil completo de "Empresa ABC" con datos SUNAT y contratos en 2023
- Resumen de proveedores más activos que el promedio en 2022

### Características de Preguntas Intermedias

- Múltiples filtros
- GROUP BY con agregaciones
- Funciones de fecha (EXTRACT)
- Comparaciones entre períodos
- ORDER BY con LIMIT
- Combinación de criterios (nombre + año + moneda)

---

## 🔴 PREGUNTAS DIFÍCILES

_Consultas complejas con JOINs, subconsultas, funciones de ventana y análisis avanzados_

### Análisis de Diversificación

- ¿Cuáles son los proveedores más diversificados (trabajan con múltiples entidades) en 2023?
- Proveedores que trabajan con más de 5 entidades diferentes
- Ranking de diversificación por número de entidades contratantes

### Análisis de Crecimiento y Tendencias

- ¿Cuál es la evolución de contratos entre 2020 y 2023 para proveedores establecidos vs nuevos?
- Tendencia de crecimiento del "Ministerio de Educación" entre 2019 y 2023
- Análisis de crecimiento de montos por tipo de empresa entre 2020-2023
- Proveedores con mayor crecimiento interanual

### Análisis de Concentración y Competencia

- ¿Qué entidades tienen mayor concentración con pocos proveedores en 2023?
- ¿Quiénes son los competidores directos de "Constructora ABC"?
- Proveedores que trabajan juntos en las mismas entidades
- Análisis de monopolio y concentración de mercado

### Análisis de Anomalías

- ¿Cuáles son los contratos con montos atípicos en 2023?
- Contratos fuera de lo normal por desviación estándar
- Identificación de outliers en montos de contratación
- Análisis de z-score para detectar anomalías

### Análisis con Window Functions

- Ranking detallado con percentiles de proveedores en 2023
- Análisis de contratos consecutivos de "Empresa XYZ"
- Duración promedio de contratos por proveedor y entidad
- Análisis de continuidad temporal en adjudicaciones

### Análisis de Correlaciones

- Comparación de rendimiento entre tipos de empresa (jurídica vs natural)
- Análisis de continuidad de contratos (consecutivos vs aislados)
- Proveedores nuevos vs establecidos con categorización automática
- Patrones de colaboración entre proveedores

### Análisis Predictivo Básico

- Proyección de tendencias de crecimiento por entidad
- Análisis de estacionalidad y patrones temporales
- Identificación de ciclos de contratación
- Predicción de comportamiento futuro basado en históricos

### Análisis Estadísticos Avanzados

- Cálculo de percentiles y deciles de proveedores
- Análisis de correlación entre variables
- Estudios de concentración de mercado
- Análisis de varianza en montos de contratación

### Características de Preguntas Difíciles

- JOINs entre múltiples tablas (transparencia_sunat + contratos_orden_servicio)
- Subconsultas complejas (CTEs)
- Window functions (RANK, LAG, LEAD, NTILE, PERCENT_RANK)
- Análisis estadísticos (STDDEV, percentiles, z-score)
- Lógica condicional compleja (CASE WHEN)
- Correlaciones y análisis comparativos
- Agregaciones anidadas
- Funciones analíticas avanzadas

---

## Estructura de Datos Utilizada

### Tablas Principales

- **transparencia_sunat**: Información de proveedores registrados en SUNAT

  - ruc_proveedor, nombre_proveedor, tipo_empresa_persona_juridica_natural
  - tipo_contribuyente, monto_girado, fecha_de_inicio_de_actividades

- **contratos_orden_servicio**: Información de contratos públicos
  - ruc_proveedor, nombre_proveedor, entidad_contratante
  - objeto_contrato, descripcion, monto, moneda
  - fecha_inicio, fecha_fin, tipo_contrato

### Campos Clave para Análisis

- **Identificación**: ruc_proveedor, nombre_proveedor
- **Temporal**: fecha_inicio, fecha_fin, año (EXTRACT)
- **Financiero**: monto, moneda
- **Categórico**: tipo_empresa, tipo_contribuyente, tipo_contrato
- **Relacional**: entidad_contratante

---

## Patrones de Consulta por Dificultad

### Fáciles

```sql
SELECT campo FROM tabla WHERE condicion_simple LIMIT 1;
```

### Intermedias

```sql
SELECT campos, COUNT(*), SUM(monto)
FROM tabla
WHERE condiciones_multiples
GROUP BY campo
ORDER BY agregacion DESC
LIMIT n;
```

### Difíciles

```sql
WITH cte AS (
  SELECT campos, window_function() OVER (PARTITION BY campo ORDER BY campo)
  FROM tabla1 t1
  JOIN tabla2 t2 ON t1.id = t2.id
  WHERE condiciones_complejas
)
SELECT campos_calculados,
       CASE WHEN condicion THEN valor END,
       statistical_function()
FROM cte
GROUP BY campos
HAVING condiciones_agregadas
ORDER BY campos_complejos;
```

---

## Recomendaciones de Uso

### Para Principiantes

Comenzar con preguntas fáciles para familiarizarse con:

- Estructura de datos
- Campos disponibles
- Sintaxis básica de consultas

### Para Nivel Intermedio

Avanzar hacia preguntas que incluyan:

- Agregaciones y agrupaciones
- Filtros temporales
- Análisis comparativos simples

### Para Nivel Avanzado

Explorar preguntas complejas que permitan:

- Análisis de patrones
- Detección de anomalías
- Estudios de correlación
- Análisis predictivos básicos

---

_Documento generado basado en el análisis de `baseline_templates.py` - Sistema de generación de consultas SQL para análisis de contratación pública_
