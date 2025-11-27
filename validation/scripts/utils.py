import csv
import os
from datetime import datetime

import pandas as pd
import psycopg2
from psycopg2 import OperationalError, extras


########################################################################
# 1. Funciones para manejo de base de datos con psycopg2-binary
########################################################################
def init_database():
    """Inicializa conexión independiente a PostgreSQL usando psycopg2-binary."""
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5632")
    db_name = os.getenv("POSTGRES_DB", "procurement-mcp-db")
    user = os.getenv("POSTGRES_USER", "postgres")
    password = os.getenv("POSTGRES_PASSWORD", "123456")

    try:
        conn = psycopg2.connect(host=host, port=port, dbname=db_name, user=user, password=password)
        # sanity check
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
            cur.fetchone()
        print("✅ Conexión a base de datos exitosa")
        return conn
    except OperationalError as e:
        raise RuntimeError(f"Error conectando a base de datos: {e}")


def execute_query_df(query: str, conn, params=None) -> pd.DataFrame:
    """
    Ejecuta una consulta SQL y retorna siempre un pandas.DataFrame.
    - SELECT: retorna las filas y columnas reales.
    - INSERT/UPDATE/DELETE/DDL: hace commit y retorna un DataFrame con columnas ['status','rowcount'].
    Usa parámetros seguros (tuple/dict) en `params` para evitar SQL injection.
    """
    try:
        # DictCursor permite acceder por nombre de columna si lo necesitas
        with conn.cursor(cursor_factory=extras.DictCursor) as cur:
            cur.execute(query, params)
            # ¿La consulta tiene resultado tabular?
            if cur.description is not None:
                rows = cur.fetchall()
                cols = [desc.name for desc in cur.description]
                df = pd.DataFrame(rows, columns=cols)
                return df.reset_index(drop=True)
            else:
                affected = cur.rowcount
                conn.commit()
                return pd.DataFrame(
                    [{"status": "OK", "rowcount": affected}],
                    columns=["status", "rowcount"],
                )
    except Exception as e:
        # Si quieres capturar el error en DataFrame en vez de lanzar excepción, cambia este raise por un DataFrame.
        raise RuntimeError(f"Error ejecutando query: {e}")


def close_connection(conn):
    """Cierra la conexión a la base de datos."""
    if conn:
        conn.close()
        print("🔒 Conexión cerrada")


########################################################################
# 2. Funciones para manejo de IDs incrementales y tracking
########################################################################


def get_next_id(prefix="basic", base_dir="../queries"):
    """
    Lee el próximo ID disponible desde el CSV específico del PREFIX y lo actualiza.
    Retorna el ID actual y actualiza el archivo para el siguiente.
    Crea la estructura de directorios y archivos si no existen.
    """
    # Crear directorio específico para el prefix
    prefix_dir = os.path.join(os.path.dirname(__file__), base_dir, prefix)
    os.makedirs(prefix_dir, exist_ok=True)

    csv_path = os.path.join(prefix_dir, "id_tracker.csv")

    # Leer el ID actual
    if os.path.exists(csv_path):
        with open(csv_path, "r") as f:
            reader = csv.DictReader(f)
            row = next(reader)
            current_id = int(row["next_id"])
    else:
        current_id = 1

    # Actualizar para el siguiente ID
    next_id = current_id + 1
    with open(csv_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["next_id"])
        writer.writerow([next_id])

    return current_id


def add_question_to_summary(execution_id, prefix, question, json_filename, base_dir="../queries"):
    """
    Agrega una nueva entrada al CSV de resumen de preguntas específico del PREFIX.
    Crea el archivo CSV con headers si no existe.
    """
    # Crear directorio específico para el prefix
    prefix_dir = os.path.join(os.path.dirname(__file__), base_dir, prefix)
    os.makedirs(prefix_dir, exist_ok=True)

    csv_path = os.path.join(prefix_dir, "questions_summary.csv")
    execution_date = datetime.utcnow().isoformat()

    # Crear archivo con headers si no existe
    if not os.path.exists(csv_path):
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["execution_id", "prefix", "question", "json_filename", "execution_date"]
            )

    # Agregar nueva fila
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([execution_id, prefix, question, json_filename, execution_date])


def initialize_prefix_structure(prefix, base_dir="../queries"):
    """
    Inicializa la estructura de directorios y archivos CSV para un PREFIX específico.
    Crea el directorio, id_tracker.csv y questions_summary.csv si no existen.
    """
    # Crear directorio específico para el prefix
    prefix_dir = os.path.join(os.path.dirname(__file__), base_dir, prefix)
    os.makedirs(prefix_dir, exist_ok=True)

    # Inicializar id_tracker.csv si no existe
    id_tracker_path = os.path.join(prefix_dir, "id_tracker.csv")
    if not os.path.exists(id_tracker_path):
        with open(id_tracker_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["next_id"])
            writer.writerow([1])

    # Inicializar questions_summary.csv si no existe
    summary_path = os.path.join(prefix_dir, "questions_summary.csv")
    if not os.path.exists(summary_path):
        with open(summary_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                ["execution_id", "prefix", "question", "json_filename", "execution_date"]
            )

    print(f"✅ Estructura inicializada para PREFIX '{prefix}' en: {prefix_dir}")
    return prefix_dir
