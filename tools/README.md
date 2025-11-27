# Documentación de los agentes SQL

Este directorio contiene dos implementaciones de agentes basados en LangGraph que permiten interrogar la base de datos PostgreSQL de contrataciones públicas:

- **`main_generate.py`** – Agente original, pensado para devolver respuestas en lenguaje natural.
- **`main_rows.py`** – Versión optimizada que devuelve exclusivamente los datos crudos (JSON) y limita el número de reintentos.

---

## 1. `main_generate.py`

| Aspecto             | Descripción                                                                                                                                        |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Propósito**       | Responder preguntas en español, produciendo una explicación narrativa (listas, párrafos, etc.).                                                    |
| **LLM**             | `anthropic:claude-sonnet-4-20250514` (temperatura 0).                                                                                              |
| **Flujo del grafo** | `list_tables → call_get_schema → get_schema → generate_query ⇄ check_query ⇄ run_query → generate_query` (bucle hasta que el LLM decide terminar). |
| **Finalización**    | Cuando el LLM produce un _mensaje final_ sin `tool_calls` (texto libre).                                                                           |
| **Salida**          | Se devuelve `last_message.content`, es decir, la explicación generada por el modelo.                                                               |
| **Reintentos**      | Ilimitados: el grafo sigue mientras existan `tool_calls`.                                                                                          |

### Pasos clave

1. **`generate_query`**: El LLM elabora la sentencia SQL.
2. **`run_query`**: Ejecuta la consulta mediante `sql_db_query`.
3. **`check_query`**: Si la ejecución falla, el LLM corrige la sentencia.
4. Ciclo hasta éxito ➔ redacción narrativa ➔ retorno al usuario.

---

## 2. `main_rows.py`

### ¿Por qué una nueva versión?

Para casos de uso programáticos (dashboards, APIs, notebooks) interesa obtener:

- La consulta final ejecutada.
- Los encabezados de las columnas.
- Las filas resultantes.

Sin gastar _tokens_ en la redacción de un texto que será descartado.

### Cambios principales

| Cambio                              | Explicación                                                                                                                 |
| ----------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| **Supresión de la redacción final** | El grafo se detiene en `run_query`; no existe un nodo que pida al LLM explicar el resultado.                                |
| **Extracción directa**              | Se localiza la última llamada a `sql_db_query`, se ejecuta con SQLAlchemy y se serializa el resultado.                      |
| **Respuesta JSON**                  | El endpoint `consultar_contrataciones_json` devuelve `{ query, columns, rows }`.                                            |
| **Serialización**                   | Fechas → ISO-8601, `Decimal` → `float`.                                                                                     |
| **Reintentos limitados**            | Nuevo contador `attempt` en el estado del grafo (máx. 3). `_needs_retry` decide si se vuelve a `check_query` o se finaliza. |

### Flujo del grafo

```
START
 └─ list_tables (inicia contador attempt=0)
     └─ call_get_schema
         └─ get_schema (sql_db_schema)
             └─ generate_query  ──┐
                                 │ (si genera tool_call)
             ┌───────────────────┘
             ▼
         check_query (revisión / reescritura)
             ▼
         run_query (sql_db_query)
             └─ _needs_retry → END  (o regresa a check_query si falló y attempt ≤ 3)
```

### Ejemplo de salida

```json
{
  "query": "SELECT nombre_proveedor, total FROM ... LIMIT 5;",
  "columns": ["nombre_proveedor", "total"],
  "rows": [
    ["CONSORCIO TUPAC AMARU", 1525406.55],
    ["COLTON S.A.C.", 1361471.86]
  ]
}
```

---

## 3. Diferencias resumidas

|                               | `main_generate.py`  | `main_rows.py`           |
| ----------------------------- | ------------------- | ------------------------ |
| **Objetivo**                  | Respuesta narrativa | Datos crudos JSON        |
| **Tokens usados**             | Más (texto final)   | Menos (sin narrativa)    |
| **Salida**                    | Texto en español    | `{query, columns, rows}` |
| **Límite de reintentos**      | Ilimitado           | 3                        |
| **Consumo de LLM tras éxito** | Sí (redacción)      | No                       |

---

## 4. Ejecución local

```bash
# Dentro de /tools (virtualenv activado)
python main_generate.py   # Respuesta en español
python main_rows.py       # Respuesta JSON
```

### API (FastMCP)

- `main_generate.py` expone `consultar_contrataciones` en `http://localhost:8000/sse`.
- `main_rows.py` expone `consultar_contrataciones_json` en `http://localhost:8001/sse`.

---

## 5. Personalizar el número de reintentos

En `main_rows.py` modifica la constante interna del condicional `_needs_retry`:

```python
if state["attempt"] <= 5:  # ← nuevo límite
    return "check_query"
```

---

¡Listo! Con esta documentación deberías poder elegir rápidamente qué versión usar y entender sus diferencias internas.
