from dotenv import load_dotenv

load_dotenv()

import os
import time
from typing import List, TypedDict

from langchain.chat_models import init_chat_model
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_community.utilities import SQLDatabase
from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from mcp.server.fastmcp import FastMCP

# ── DB ───────────────────────────────────────────────────────────────────────


def init_sql_database_with_retries(max_retries: int = 5, delay: int = 3) -> SQLDatabase:
    uri = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{db_name}"
    last_exception = None

    for attempt in range(1, max_retries + 1):
        try:
            print(f"🔁 Intento {attempt} de conexión a PostgreSQL...")
            db = SQLDatabase.from_uri(uri)
            # Validamos la conexión ejecutando un query simple
            db.run("SELECT 1")
            print("✅ Conexión a PostgreSQL exitosa")
            return db
        except Exception as e:
            print(f"⚠️ Error al conectar a PostgreSQL: {e}")
            last_exception = e
            if attempt < max_retries:
                time.sleep(delay)

    raise RuntimeError(
        f"No se pudo conectar a PostgreSQL después de {max_retries} intentos"
    ) from last_exception


host = os.getenv("POSTGRES_HOST")
port = os.getenv("POSTGRES_PORT")
db_name = os.getenv("POSTGRES_DB")
user = os.getenv("POSTGRES_USER")
password = os.getenv("POSTGRES_PASSWORD")

db = init_sql_database_with_retries()

# ── LLM y tools SQL ──────────────────────────────────────────────────────────
llm = init_chat_model("anthropic:claude-sonnet-4-20250514", temperature=0.0)
toolkit = SQLDatabaseToolkit(db=db, llm=llm)
tools = toolkit.get_tools()

get_schema_tool = next(tool for tool in tools if tool.name == "sql_db_schema")
get_schema_node = ToolNode([get_schema_tool], name="get_schema")

run_query_tool = next(tool for tool in tools if tool.name == "sql_db_query")
run_query_node = ToolNode([run_query_tool], name="run_query")


async def list_tables(state: MessagesState):
    tool_call = {
        "name": "sql_db_list_tables",
        "args": {},
        "id": "abc123",
        "type": "tool_call",
    }
    tool_call_message = AIMessage(content="", tool_calls=[tool_call])
    list_tables_tool = next(tool for tool in tools if tool.name == "sql_db_list_tables")
    tool_message = await list_tables_tool.ainvoke(tool_call)
    response = AIMessage(f"Tablas disponibles: {tool_message.content}")
    return {"messages": [tool_call_message, tool_message, response]}


async def call_get_schema(state: MessagesState):
    llm_with_tools = llm.bind_tools([get_schema_tool], tool_choice="any")
    response = await llm_with_tools.ainvoke(state["messages"])
    return {"messages": [response]}


async def generate_query(state: MessagesState):
    system_message = {
        "role": "system",
        "content": f"""
            Eres un agente diseñado para interactuar con una base de datos SQL.
            Dada una pregunta de entrada, crea una consulta {db.dialect} sintácticamente correcta para ejecutar,
            luego observa los resultados de la consulta y devuelve la respuesta. A menos que el usuario
            especifique un número específico de ejemplos que desee obtener, siempre limita tu
            consulta a un máximo de 5 resultados.

            Puedes ordenar los resultados por una columna relevante para devolver los ejemplos
            más interesantes de la base de datos. Nunca consultes todas las columnas de una tabla específica,
            solo solicita las columnas relevantes dada la pregunta.

            IMPORTANTE: Siempre incluye en tus consultas los campos de 'ruc_proveedor','nombre_proveedor','fecha_de_inicio_de_actividades', 'monto_girado', 'monto' si están disponibles en las tablas consultadas.

            IMPORTANTE: La tabla contratos_orden_servicio tiene la columna tipo_contrato que puede ser 'CONTRATO' o 'ORDEN SERVICIO' y debes usarla si te piden detalles de contratos o ordenes de servicio. tambien tiene la columna 'fecha_inicio' y 'fecha_fin' que son las fechas de inicio y fin del contrato o orden de servicio.

            NO hagas ninguna declaración DML (INSERT, UPDATE, DELETE, DROP, etc.) en la base de datos.
        """,
    }
    llm_with_tools = llm.bind_tools([run_query_tool])
    response = await llm_with_tools.ainvoke([system_message] + state["messages"])
    return {"messages": [response]}


async def check_query(state: MessagesState):
    system_message = {
        "role": "system",
        "content": f"""
            Eres un experto en SQL con gran atención al detalle.
            Revisa dos veces la consulta {db.dialect} para detectar errores comunes, incluyendo:
            - Usar NOT IN con valores NULL
            - Usar UNION cuando debería haberse usado UNION ALL
            - Usar BETWEEN para rangos exclusivos
            - Incompatibilidad de tipos de datos en predicados
            - Citar correctamente los identificadores
            - Usar el número correcto de argumentos para funciones
            - Convertir al tipo de datos correcto
            - Usar las columnas apropiadas para las uniones

            Si hay alguno de los errores mencionados, reescribe la consulta. Si no hay errores,
            simplemente reproduce la consulta original.

            Llamarás a la herramienta apropiada para ejecutar la consulta después de ejecutar esta verificación.
        """,
    }
    tool_call = state["messages"][-1].tool_calls[0]
    user_message = {"role": "user", "content": tool_call["args"]["query"]}
    llm_with_tools = llm.bind_tools([run_query_tool], tool_choice="any")
    response = await llm_with_tools.ainvoke([system_message, user_message])
    response.id = state["messages"][-1].id
    return {"messages": [response]}


def should_continue(state: MessagesState):
    if not state["messages"][-1].tool_calls:
        return END
    return "check_query"


# ── LangGraph ────────────────────────────────────────────────────────────────

builder = StateGraph(MessagesState)
builder.add_node(list_tables)
builder.add_node(call_get_schema)
builder.add_node(get_schema_node, "get_schema")
builder.add_node(generate_query)
builder.add_node(check_query)
builder.add_node(run_query_node, "run_query")

builder.add_edge(START, "list_tables")
builder.add_edge("list_tables", "call_get_schema")
builder.add_edge("call_get_schema", "get_schema")
builder.add_edge("get_schema", "generate_query")
builder.add_conditional_edges("generate_query", should_continue)
builder.add_edge("check_query", "run_query")
builder.add_edge("run_query", "generate_query")

agent = builder.compile()

# ── MCP Tools ────────────────────────────────────────────────────────────────

mcp = FastMCP("ContratacionesSQLAgent", host="0.0.0.0", port=8000)


class SQLResponse(TypedDict):
    answer: str


@mcp.tool()
async def consultar_contrataciones(pregunta: str) -> SQLResponse:
    """Realiza consultas sobre órdenes de servicio y contrataciones públicas a través de PostgreSQL."""
    try:
        result = await agent.ainvoke({"messages": [{"role": "user", "content": pregunta}]})
        last_message = result["messages"][-1]
        return {"answer": last_message.content}
    except Exception as e:
        return {"answer": f"Ocurrió un error al procesar la consulta: {str(e)}"}


class TablasResponse(TypedDict):
    tablas: List[str]


@mcp.tool()
async def obtener_tablas_contrataciones() -> TablasResponse:
    """Retorna las tablas disponibles en la base de datos de contrataciones públicas."""
    try:
        return {"tablas": db.get_usable_table_names()}
    except Exception as e:
        return {"tablas": [f"Error al obtener tablas: {str(e)}"]}


# ── Ejecutar servidor (SSE por defecto en http://localhost:8000/sse) ──────────
# if __name__ == "__main__":
#    mcp.run(transport="streamable-http")

# ── Ejecutar local ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import asyncio

    async def main():
        pregunta = "¿Cuántos contratos y por cuanto monto tuvo GOMEZ CASTRO JUANA en el 2007?"
        resultado = await consultar_contrataciones(pregunta)
        print("🔍 Resultado:", resultado)

        tablas = await obtener_tablas_contrataciones()
        print("📋 Tablas:", tablas)

    asyncio.run(main())
