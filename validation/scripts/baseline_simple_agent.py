# simple_sql_agent.py
# Baseline B: Agente de un solo nodo (LangGraph) que genera SQL en un paso.
# Requisitos:
#   pip install langchain langchain-openai langgraph python-dotenv
#   Crear archivo .env con: OPENAI_API_KEY="sk-..."
#
# Uso:
#   from simple_sql_agent import ask_sql
#   sql = ask_sql("¿Cuánto adjudicó el MEF a ACME S.A. en 2022?")
#   print(sql)

import os
import re
from typing import TypedDict

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph

# Cargar variables de entorno desde .env
load_dotenv()

# Verificar que la API key esté disponible
if not os.getenv("OPENAI_API_KEY"):
    raise ValueError(
        "OPENAI_API_KEY no encontrada. "
        "Asegúrate de tener un archivo .env con OPENAI_API_KEY='tu-api-key' "
        "o exporta la variable: export OPENAI_API_KEY='tu-api-key'"
    )


# ---------- Estado ----------
class SQLState(TypedDict):
    question: str
    sql_query: str


# ---------- LLM usando LangChain ----------
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

# ---------- Prompt (esquema + reglas mínimas) ----------
SCHEMA_BLOCK = """
Esquema de la base de datos (PostgreSQL):

Tabla: transparencia_sunat
- ruc_proveedor (TEXT)
- nombre_proveedor (TEXT)
- monto_girado (NUMERIC)
- tipo_empresa_persona_juridica_natural (TEXT)
- tipo_contribuyente (TEXT)
- fecha_de_inicio_de_actividades (DATE)

Tabla: contratos_orden_servicio
- ruc_proveedor (TEXT)
- nombre_proveedor (TEXT)
- entidad_contratante (TEXT)
- objeto_contrato (TEXT)
- descripcion (TEXT)
- moneda (TEXT)
- monto (NUMERIC)
- fecha_inicio (DATE)
- fecha_fin (DATE)
- tipo_contrato (TEXT)

Reglas de salida:
- Devuelve SOLO la consulta SQL ejecutable en PostgreSQL (sin explicación).
- Usa nombres de tablas/columnas EXACTOS.
- Para filtrar por año, usa EXTRACT(YEAR FROM fecha_inicio) = <anio>.
- Para texto, usa ILIKE '%...%'.
- Si haces JOIN, usa ON co.ruc_proveedor = ts.ruc_proveedor.
- Prefiere contratos_orden_servicio para montos por contrato/entidad/fechas.
- En tipo_contrato, están CONTRATO o ORDEN SERVICIO.
- No inventes tablas ni columnas.
"""


def _extract_sql_from_content(content: str) -> str:
    """Extrae la consulta SQL del contenido de la respuesta del modelo."""
    if not content:
        return ""

    txt = content.strip()

    # Si hay bloques de código con ```
    if "```" in txt:
        parts = txt.split("```")
        if len(parts) >= 3:  # Debe tener al menos apertura y cierre
            # Buscar bloque que contenga "sql" en la etiqueta
            for i in range(0, len(parts) - 1, 2):  # Solo índices pares (antes de ```)
                if i + 1 < len(parts):
                    label = parts[i].strip().lower()
                    if "sql" in label or label == "":
                        sql_content = parts[i + 1].strip()
                        if sql_content:
                            return _clean_sql(sql_content)
            # Fallback: primer bloque no vacío
            for i in range(1, len(parts), 2):  # Índices impares (contenido de bloques)
                if parts[i].strip():
                    return _clean_sql(parts[i].strip())

    # Si no hay bloques de código, limpiar el contenido completo
    return _clean_sql(txt)


def _clean_sql(sql_text: str) -> str:
    """Limpia el texto SQL eliminando prefijos innecesarios y normalizando espacios."""
    if not sql_text:
        return ""

    # Dividir en líneas y procesar
    lines = sql_text.split("\n")
    sql_lines = []

    for line in lines:
        line = line.strip()
        # Saltar líneas vacías, comentarios y prefijos comunes
        if not line or line.startswith("#") or line.startswith("--"):
            continue
        # Remover prefijos como "sql" al inicio de la línea
        if line.lower().startswith("sql"):
            line = line[3:].strip()
        if line:  # Solo agregar si queda contenido después de limpiar
            sql_lines.append(line)

    # Unir en una sola línea con espacios simples
    result = " ".join(sql_lines)

    # Normalizar espacios múltiples
    result = re.sub(r"\s+", " ", result)

    return result.strip()


# ---------- Nodo único: generar SQL ----------
def generate_sql_node(state: SQLState) -> SQLState:
    question = state["question"]

    system_msg = (
        "Eres un generador de SQL para PostgreSQL. "
        "Tu única tarea es producir una consulta SQL válida para responder la pregunta dada."
    )
    user_msg = f"""{SCHEMA_BLOCK}

Pregunta del usuario:
{question}

Recuerda: devuelve SOLO la consulta SQL, sin comentarios ni texto adicional.
"""

    messages = [SystemMessage(content=system_msg), HumanMessage(content=user_msg)]

    response = llm.invoke(messages)
    content = response.content or ""
    sql = _extract_sql_from_content(content)
    return {"sql_query": sql, "question": question}


# ---------- Grafo ----------
graph = StateGraph(SQLState)
graph.add_node("gen_sql", generate_sql_node)
graph.set_entry_point("gen_sql")
graph.add_edge("gen_sql", END)
app = graph.compile()


# ---------- Función de conveniencia ----------
def ask_sql(question: str) -> str:
    out = app.invoke({"question": question, "sql_query": ""})
    return out.get("sql_query", "")


# ---------- Main para pruebas ----------
def main():
    """Función principal para probar el agente con algunas preguntas de ejemplo."""
    print("=== Probando el Agente SQL Simple ===\n")

    # Lista de preguntas de prueba
    preguntas_prueba = [
        "¿Cuánto adjudicó el MEF a ACME S.A. en 2022?",
        "¿Cuáles son los proveedores con mayor monto adjudicado en 2023?",
        "¿Qué contratos tiene la empresa CONSTRUCTORA ABC en el año 2022?",
        "¿Cuál es el monto total adjudicado por el Ministerio de Salud?",
        "¿Cuántos contratos de servicios se firmaron en 2023?",
    ]

    for i, pregunta in enumerate(preguntas_prueba, 1):
        print(f"Pregunta {i}: {pregunta}")
        try:
            sql_resultado = ask_sql(pregunta)
            print(f"SQL generado:\n{sql_resultado}")
        except Exception as e:
            print(f"Error al generar SQL: {e}")
        print("-" * 80)


if __name__ == "__main__":
    main()
