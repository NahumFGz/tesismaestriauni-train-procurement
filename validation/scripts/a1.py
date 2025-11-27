import re

import pandas as pd
from utils import (
    add_question_to_summary,
    close_connection,
    execute_query_df,
    get_next_id,
    init_database,
    initialize_prefix_structure,
)

conn = init_database()

###########################################
# 1. Variables globales de configuración
###########################################
PREFIX = "advanced"

QUESTION = """
Cuantos proveedores que iniciaron sus actividades en febrero del 2021 en adelante han firmado ordenes de servicio con la municipalidad distrital de los olivos, quiero el top 15 ordenados por la cantidad de ordenes de servicio y el monto total ordenes de servicio, considera buscar nombre silmares a la entidad contratante.
"""

QUERY = """
SELECT t.ruc_proveedor, t.nombre_proveedor, t.fecha_de_inicio_de_actividades, COUNT(c.ruc_proveedor) AS cantidad_ordenes_servicio, SUM(c.monto) AS monto_total_ordenes_servicio FROM transparencia_sunat t INNER JOIN contratos_orden_servicio c ON t.ruc_proveedor = c.ruc_proveedor WHERE t.fecha_de_inicio_de_actividades >= '2021-02-01' AND c.tipo_contrato = 'ORDEN SERVICIO' AND UPPER(c.entidad_contratante) LIKE '%MUNICIPALIDAD%DISTRITAL%OLIVOS%' GROUP BY t.ruc_proveedor, t.nombre_proveedor, t.fecha_de_inicio_de_actividades ORDER BY cantidad_ordenes_servicio DESC, monto_total_ordenes_servicio DESC LIMIT 15;
"""

########################################################################
# 2. Generar y ejecutar queries a partir de los datos seleccionados
########################################################################
initialize_prefix_structure(PREFIX)


def build_expected_data(conn, prefix=None):
    """
    Ejecuta la QUERY global manual para obtener los datos esperados.
    Usa las variables globales QUERY y QUESTION.
    Retorna una lista de diccionarios con los datos esperados y las preguntas.
    """
    global PREFIX, QUESTION, QUERY

    if prefix is None:
        prefix = PREFIX

    expected_data = []
    questions = []

    # Ejecutar la query manual global
    df = execute_query_df(QUERY, conn)

    if df.empty:
        # Si no se encontraron resultados
        expected_columns = []
        expected_rows = []
    else:
        # Obtener columnas y filas del resultado
        expected_columns = list(df.columns)
        # Convertir timestamps y otros tipos problemáticos
        df_clean = df.copy()
        for col in df_clean.columns:
            if df_clean[col].dtype == "datetime64[ns]" or pd.api.types.is_datetime64_any_dtype(
                df_clean[col]
            ):
                df_clean[col] = df_clean[col].dt.strftime("%Y-%m-%d")
        expected_rows = df_clean.where(pd.notnull(df_clean), None).values.tolist()

    # Usar la pregunta global (limpiar saltos de línea)
    pregunta_limpia = re.sub(r"\s+", " ", QUESTION.replace("\n", " ").replace("\t", " ")).strip()
    questions.append(pregunta_limpia)

    # Limpiar saltos de línea en la query

    sql_query = re.sub(r"\s+", " ", QUERY.replace("\n", " ").replace("\t", " ")).strip()

    expected_item = {
        "sql_query": sql_query,
        "columns": expected_columns,
        "rows": expected_rows,
        "row_count": len(expected_rows),
        "column_count": len(expected_columns),
    }

    expected_data.append(expected_item)

    print(f"✅ Se generaron {len(expected_data)} datos esperados usando query manual")
    return expected_data, questions


# Uso:
expected_data, questions = build_expected_data(conn)
expected_data, questions

####################################################
# 3. Generar queries con el agente en produccion
####################################################
import asyncio

from our_agent import consultar_contrataciones_json


def clean_date_formats(rows):
    """
    Limpia el formato de las fechas en las filas de datos.
    Convierte fechas ISO con hora (2002-02-01T00:00:00) a solo fecha (2002-02-01).
    """
    if not rows:
        return rows

    cleaned_rows = []
    for row in rows:
        if isinstance(row, list):
            cleaned_row = []
            for item in row:
                if isinstance(item, str) and "T00:00:00" in item:
                    # Remover la parte de tiempo si es medianoche
                    cleaned_row.append(item.split("T")[0])
                elif isinstance(item, str) and item.count("-") == 2 and "T" in item:
                    # Otros formatos de datetime ISO
                    cleaned_row.append(item.split("T")[0])
                else:
                    cleaned_row.append(item)
            cleaned_rows.append(cleaned_row)
        else:
            cleaned_rows.append(row)

    return cleaned_rows


async def build_agent_data(questions):
    """
    A partir de la lista de preguntas, consulta el agente con consultar_contrataciones_json()
    y retorna los datos generados por el agente.
    """
    agent_data = []

    for pregunta in questions:
        # Llamada al agente
        resultado = await consultar_contrataciones_json(pregunta)

        # Limpiar formato de fechas en las filas
        cleaned_rows = clean_date_formats(resultado.get("rows", []))

        # Limpiar la query reemplazando saltos de línea y múltiples espacios
        sql_query = resultado.get("query", "")
        # Reemplazar saltos de línea y tabs con espacios
        sql_query = sql_query.replace("\n", " ").replace("\t", " ")
        # Usar regex para normalizar espacios múltiples de manera más controlada
        sql_query = re.sub(r"\s+", " ", sql_query).strip()

        agent_item = {
            "sql_query": sql_query,
            "columns": resultado.get("columns", []),
            "rows": cleaned_rows,
            "row_count": len(cleaned_rows),
            "column_count": len(resultado.get("columns", [])),
        }

        agent_data.append(agent_item)

    print(f"✅ Se generaron {len(agent_data)} datos del agente")
    return agent_data


# Paso 1: generar datos del agente
agent_data = asyncio.run(build_agent_data(questions))
agent_data


##############################################
# 4. Baseline - templates
##############################################
import json
import os
from datetime import datetime

from baseline_templates import generar_query_baseline_cleaned


def build_baseline_template_data(questions, conn):
    """
    Para cada pregunta:
      1) Genera la SQL baseline con generar_query_baseline_cleaned()
      2) Ejecuta la SQL en la BD (usando execute_query_df)
      3) Retorna los datos de baseline template

    Si la query NO se ejecuta (error), baseline_columns y baseline_rows serán [].
    """
    baseline_template_data = []

    for pregunta in questions:
        sql_query = ""
        baseline_columns, baseline_rows = [], []

        try:
            # 1) Generar SQL baseline (limpia saltos/espacios según tu helper)
            sql_query = generar_query_baseline_cleaned(pregunta) or ""
            sql_query = re.sub(r"\s+", " ", sql_query).strip()

            # 2) Ejecutar en la BD
            df = execute_query_df(sql_query, conn)

            # Asegurar None en lugar de NaN para serialización JSON limpia
            if isinstance(df, pd.DataFrame):
                baseline_columns = list(df.columns)
                # Convertir timestamps y otros tipos problemáticos
                df_clean = df.copy()
                for col in df_clean.columns:
                    if df_clean[
                        col
                    ].dtype == "datetime64[ns]" or pd.api.types.is_datetime64_any_dtype(
                        df_clean[col]
                    ):
                        df_clean[col] = df_clean[col].dt.strftime("%Y-%m-%d")
                baseline_rows = df_clean.where(pd.notnull(df_clean), None).values.tolist()
            else:
                # Por si execute_query_df retornara otro tipo (no debería)
                baseline_columns, baseline_rows = [], []

        except Exception:
            # Si falla la ejecución o la generación de la SQL, dejamos vacíos
            baseline_columns, baseline_rows = [], []

        # 3) Armar el item con la estructura solicitada
        baseline_item = {
            "sql_query": sql_query.replace("\n", " "),
            "columns": baseline_columns,
            "rows": baseline_rows,
            "row_count": len(baseline_rows),
            "column_count": len(baseline_columns),
        }

        baseline_template_data.append(baseline_item)

    print(f"✅ Se generaron {len(baseline_template_data)} datos de baseline template")
    return baseline_template_data


# Ejemplo de uso con una sola pregunta (puedes pasar tu lista 'questions'):
baseline_template_data = build_baseline_template_data(questions, conn)
baseline_template_data


##############################################
# 5. Baseline - Agente simple
##############################################

import json
import os
from datetime import datetime

from baseline_simple_agent import ask_sql


def build_baseline_simple_agent_data(questions, conn):
    """
    Para cada pregunta genera SQL con agente simple, la ejecuta y retorna los datos.
    """
    baseline_simple_agent_data = []

    for pregunta in questions:
        sql_query = ""
        baseline_columns, baseline_rows = [], []

        try:
            # 1) Generar SQL baseline (limpia saltos/espacios según tu helper)
            sql_query = ask_sql(pregunta) or ""
            sql_query = re.sub(r"\s+", " ", sql_query).strip()

            # 2) Ejecutar en la BD
            df = execute_query_df(sql_query, conn)

            # Asegurar None en lugar de NaN para serialización JSON limpia
            if isinstance(df, pd.DataFrame):
                baseline_columns = list(df.columns)
                # Convertir timestamps y otros tipos problemáticos
                df_clean = df.copy()
                for col in df_clean.columns:
                    if df_clean[
                        col
                    ].dtype == "datetime64[ns]" or pd.api.types.is_datetime64_any_dtype(
                        df_clean[col]
                    ):
                        df_clean[col] = df_clean[col].dt.strftime("%Y-%m-%d")
                baseline_rows = df_clean.where(pd.notnull(df_clean), None).values.tolist()
            else:
                # Por si execute_query_df retornara otro tipo (no debería)
                baseline_columns, baseline_rows = [], []

        except Exception:
            # Si falla la ejecución o la generación de la SQL, dejamos vacíos
            baseline_columns, baseline_rows = [], []

        # 3) Armar el item con la estructura solicitada
        baseline_item = {
            "sql_query": sql_query.replace("\n", " "),
            "columns": baseline_columns,
            "rows": baseline_rows,
            "row_count": len(baseline_rows),
            "column_count": len(baseline_columns),
        }

        baseline_simple_agent_data.append(baseline_item)

    print(f"✅ Se generaron {len(baseline_simple_agent_data)} datos de baseline simple agent")
    return baseline_simple_agent_data


# Ejemplo de uso con una sola pregunta (puedes pasar tu lista 'questions'):
baseline_simple_agent_data = build_baseline_simple_agent_data(questions, conn)
baseline_simple_agent_data


##################################################
# 6. Función unificada para generar JSON único
##################################################

from decimal import Decimal

import numpy as np


class CustomJSONEncoder(json.JSONEncoder):
    """Encoder personalizado para manejar tipos de datos no serializables por defecto."""

    def default(self, obj):
        if pd.isna(obj):
            return None
        elif isinstance(obj, (pd.Timestamp, pd.Timedelta)):
            # Formatear solo la fecha sin hora
            return obj.strftime("%Y-%m-%d") if hasattr(obj, "strftime") else str(obj)
        elif hasattr(obj, "isoformat") and hasattr(obj, "strftime"):  # datetime, Timestamp, etc.
            # Para objetos datetime, usar solo la fecha
            return obj.strftime("%Y-%m-%d")
        elif hasattr(obj, "isoformat"):  # otros objetos con isoformat
            return obj.isoformat()
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, Decimal):
            return float(obj)
        else:
            return super().default(obj)


def build_unified_comparison_json(
    questions,
    expected_data,
    agent_data,
    baseline_template_data,
    baseline_simple_agent_data,
    prefix=None,
    base_dir="../queries",
):
    """
    Genera un único archivo JSON que contiene todas las comparaciones.
    Cada pregunta tendrá las llaves: query, expected, baseline_template, baseline_agent_simple, our_agent
    Usa ID incremental para el nombre del archivo y guarda en carpeta específica del PREFIX.
    """
    global PREFIX

    if prefix is None:
        prefix = PREFIX

    # Obtener el próximo ID incremental específico del prefix
    execution_id = get_next_id(prefix=prefix, base_dir=base_dir)

    # Crear directorio específico para el prefix
    output_dir = os.path.join(base_dir, prefix)
    os.makedirs(output_dir, exist_ok=True)

    generated_at = datetime.utcnow().isoformat()

    unified_data = []

    for i, pregunta in enumerate(questions):
        # Obtener datos de cada fuente
        expected = expected_data[i] if i < len(expected_data) else {}
        our_agent = agent_data[i] if i < len(agent_data) else {}
        baseline_template = baseline_template_data[i] if i < len(baseline_template_data) else {}
        baseline_agent_simple = (
            baseline_simple_agent_data[i] if i < len(baseline_simple_agent_data) else {}
        )

        # Crear item unificado
        unified_item = {
            "id": f"{prefix}_{execution_id}",
            "question": pregunta,
            "query": expected.get("sql_query", ""),
            "expected": {
                "columns": expected.get("columns", []),
                "rows": expected.get("rows", []),
                "row_count": expected.get("row_count", 0),
                "column_count": expected.get("column_count", 0),
            },
            "baseline_template": {
                "sql_query": baseline_template.get("sql_query", ""),
                "columns": baseline_template.get("columns", []),
                "rows": baseline_template.get("rows", []),
                "row_count": baseline_template.get("row_count", 0),
                "column_count": baseline_template.get("column_count", 0),
            },
            "baseline_agent_simple": {
                "sql_query": baseline_agent_simple.get("sql_query", ""),
                "columns": baseline_agent_simple.get("columns", []),
                "rows": baseline_agent_simple.get("rows", []),
                "row_count": baseline_agent_simple.get("row_count", 0),
                "column_count": baseline_agent_simple.get("column_count", 0),
            },
            "our_agent": {
                "sql_query": our_agent.get("sql_query", ""),
                "columns": our_agent.get("columns", []),
                "rows": our_agent.get("rows", []),
                "row_count": our_agent.get("row_count", 0),
                "column_count": our_agent.get("column_count", 0),
            },
            "complexity_level": prefix,
            "question_type": prefix,
            "generated_at": generated_at,
            "execution_id": execution_id,
        }

        unified_data.append(unified_item)

    # Generar nombre de archivo con ID incremental (formato 001_prefix.json)
    json_filename = f"{execution_id:03d}_{prefix}_unified_comparison.json"
    file_path = os.path.join(output_dir, json_filename)

    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(unified_data, f, ensure_ascii=False, indent=2, cls=CustomJSONEncoder)

    # Agregar cada pregunta al CSV de resumen específico del prefix
    for pregunta in questions:
        add_question_to_summary(execution_id, prefix, pregunta, json_filename, base_dir=base_dir)

    print(f"✅ Se generó archivo unificado: {file_path}")
    print(f"📊 Total de preguntas procesadas: {len(unified_data)}")
    print(f"🔢 ID de ejecución: {execution_id}")
    print(f"📁 Carpeta específica: {output_dir}")

    return file_path, unified_data


# Generar el archivo unificado
unified_file, unified_data = build_unified_comparison_json(
    questions, expected_data, agent_data, baseline_template_data, baseline_simple_agent_data
)

print(f"Archivo generado: {unified_file}")

#######################
# 7. Cerrar conexión
#######################

close_connection(conn)
