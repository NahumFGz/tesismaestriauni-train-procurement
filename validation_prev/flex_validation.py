#!/usr/bin/env python3
"""
Script para validar métricas FLEX binarias para Text-to-SQL
Evaluación binaria (0/1) enfocada en equivalencia semántica de contenido
Más flexible que EX tradicional, prioriza contenido sobre formato
"""

import difflib
import json
import re
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Set, Union

# Configuración de directorios
BASE_DIR = Path(__file__).parent
LEVELS = ["basic", "intermediate", "advanced"]

# Se sobrescriben en cada iteración de main() según el nivel procesado
QUERIES_DIR = BASE_DIR / "queries" / "basic"
OUTPUT_DIR = BASE_DIR / "val_simple" / "basic"


def normalize_string(text: str) -> str:
    """
    Normaliza strings para comparación flexible
    """
    if not isinstance(text, str):
        return str(text)

    # Convertir a minúsculas
    text = text.lower().strip()

    # Normalizar espacios múltiples
    text = re.sub(r"\s+", " ", text)

    # Remover caracteres especiales comunes que no afectan semántica
    text = re.sub(r'["\'\`]', "", text)

    # Normalizar puntuación
    text = text.replace(",", "").replace(".", "")

    return text


def normalize_number(value: Any) -> Union[float, str]:
    """
    Normaliza números para comparación flexible
    """
    if value is None:
        return None

    # Si ya es un número
    if isinstance(value, (int, float)):
        return float(value)

    # Intentar convertir string a número
    if isinstance(value, str):
        # Limpiar el string
        clean_value = value.strip().replace(",", "").replace(" ", "")

        try:
            # Intentar como entero
            return float(int(clean_value))
        except ValueError:
            try:
                # Intentar como decimal
                return float(Decimal(clean_value))
            except (ValueError, InvalidOperation):
                # Si no es número, devolver string normalizado
                return normalize_string(value)

    return normalize_string(str(value))


def normalize_row(row: List[Any]) -> List[Any]:
    """
    Normaliza una fila para comparación flexible
    """
    normalized = []
    for value in row:
        if value is None:
            normalized.append(None)
        elif isinstance(value, str):
            # Intentar normalizar como número primero
            norm_num = normalize_number(value)
            if isinstance(norm_num, (int, float)):
                normalized.append(norm_num)
            else:
                normalized.append(normalize_string(value))
        else:
            normalized.append(normalize_number(value))

    return normalized


def normalize_result_flex(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normaliza un resultado aplicando criterios FLEX
    """
    if not result:
        return {}

    # Extraer campos básicos
    columns = result.get("columns", [])
    rows = result.get("rows", [])

    # Normalizar columnas (orden puede no importar en algunos casos)
    normalized_columns = [
        col.lower().strip() if isinstance(col, str) else str(col) for col in columns
    ]

    # Normalizar filas
    normalized_rows = []
    for row in rows:
        if isinstance(row, list):
            normalized_rows.append(normalize_row(row))
        else:
            normalized_rows.append([normalize_number(row)])

    # Ordenar filas para comparación consistente (FLEX permite reordenamiento)
    try:
        # Convertir a tuplas para poder ordenar
        tuple_rows = [tuple(row) for row in normalized_rows]
        sorted_rows = sorted(tuple_rows)
        normalized_rows = [list(row) for row in sorted_rows]
    except (TypeError, ValueError):
        # Si no se pueden ordenar, mantener orden original
        pass

    return {
        "columns": normalized_columns,
        "rows": normalized_rows,
        "row_count": len(normalized_rows),
        "column_count": len(normalized_columns),
    }


def jaccard_similarity(set1: Set, set2: Set) -> float:
    """
    Calcula la similitud de Jaccard entre dos conjuntos
    """
    if not set1 and not set2:
        return 1.0
    if not set1 or not set2:
        return 0.0

    intersection = len(set1.intersection(set2))
    union = len(set1.union(set2))
    return intersection / union if union > 0 else 0.0


def sequence_similarity(seq1: List, seq2: List) -> float:
    """
    Calcula similitud entre dos secuencias usando SequenceMatcher
    """
    if not seq1 and not seq2:
        return 1.0
    if not seq1 or not seq2:
        return 0.0

    # Convertir a strings para comparación
    str1 = str(seq1)
    str2 = str(seq2)

    matcher = difflib.SequenceMatcher(None, str1, str2)
    return matcher.ratio()


def column_similarity(cols1: List[str], cols2: List[str]) -> float:
    """
    Calcula similitud entre conjuntos de columnas
    """
    if not cols1 and not cols2:
        return 1.0

    # Normalizar nombres de columnas
    norm_cols1 = {col.lower().strip() for col in cols1}
    norm_cols2 = {col.lower().strip() for col in cols2}

    return jaccard_similarity(norm_cols1, norm_cols2)


def rows_similarity(rows1: List[List], rows2: List[List]) -> float:
    """
    Calcula similitud entre conjuntos de filas con diferentes estrategias
    """
    if not rows1 and not rows2:
        return 1.0
    if not rows1 or not rows2:
        return 0.0

    # Estrategia 1: Coincidencia exacta de conjuntos
    try:
        set1 = {tuple(normalize_row(row)) for row in rows1}
        set2 = {tuple(normalize_row(row)) for row in rows2}
        jaccard_score = jaccard_similarity(set1, set2)

        # Si hay coincidencia perfecta, retornar 1.0
        if jaccard_score == 1.0:
            return 1.0
    except (TypeError, ValueError):
        pass

    # Estrategia 2: Similitud parcial basada en contenido
    if len(rows1) == len(rows2):
        row_similarities = []
        for r1, r2 in zip(rows1, rows2):
            # Comparar fila por fila
            if len(r1) == len(r2):
                matches = 0
                total = len(r1)
                for v1, v2 in zip(r1, r2):
                    norm_v1 = normalize_number(v1)
                    norm_v2 = normalize_number(v2)

                    if norm_v1 == norm_v2:
                        matches += 1
                    elif isinstance(norm_v1, (int, float)) and isinstance(norm_v2, (int, float)):
                        # Tolerancia numérica
                        if abs(norm_v1 - norm_v2) < 0.0001:
                            matches += 1
                        else:
                            # Similitud parcial para números cercanos
                            diff = abs(norm_v1 - norm_v2)
                            max_val = max(abs(norm_v1), abs(norm_v2), 1)
                            similarity = max(0, 1 - (diff / max_val))
                            matches += similarity
                    elif isinstance(norm_v1, str) and isinstance(norm_v2, str):
                        # Similitud de strings usando SequenceMatcher
                        matcher = difflib.SequenceMatcher(None, norm_v1, norm_v2)
                        matches += matcher.ratio()

                row_similarities.append(matches / total if total > 0 else 0)
            else:
                # Diferentes longitudes de fila
                row_similarities.append(sequence_similarity(r1, r2))

        return sum(row_similarities) / len(row_similarities) if row_similarities else 0.0

    # Estrategia 3: Similitud general usando SequenceMatcher
    return sequence_similarity(rows1, rows2)


def calculate_flex_match(expected: Dict[str, Any], actual: Dict[str, Any]) -> int:
    """
    Calcula la métrica FLEX comparando dos resultados con criterios flexibles
    Retorna un valor binario: 1 (correcto) o 0 (incorrecto)
    """
    if not expected and not actual:
        return 1

    if not expected or not actual:
        return 0

    expected_norm = normalize_result_flex(expected)
    actual_norm = normalize_result_flex(actual)

    # Verificar coincidencia exacta primero
    if expected_norm == actual_norm:
        return 1

    # Criterios FLEX: más flexible, enfocado en equivalencia semántica

    # 1. Verificar similitud de filas (criterio principal - más importante que columnas)
    rows_sim = rows_similarity(expected_norm.get("rows", []), actual_norm.get("rows", []))
    rows_match = rows_sim >= 0.85  # 85% de similitud en filas

    # 2. Verificar estructura básica (número de filas y columnas)
    expected_rc = expected_norm.get("row_count", 0)
    actual_rc = actual_norm.get("row_count", 0)
    expected_cc = expected_norm.get("column_count", 0)
    actual_cc = actual_norm.get("column_count", 0)

    # Tolerancia en número de filas (para LIMIT, OFFSET, etc.)
    row_count_tolerance = 0.15  # 15% de tolerancia (más flexible)
    if expected_rc == 0:
        row_count_match = actual_rc == 0
    else:
        row_count_diff = abs(expected_rc - actual_rc) / expected_rc
        row_count_match = row_count_diff <= row_count_tolerance

    # Verificar número de columnas con más flexibilidad
    # Permitir columnas extra si tienen al menos las mismas columnas base
    if expected_cc == 0:
        column_count_match = actual_cc == 0
    else:
        # Permitir más columnas pero no menos (columnas extra OK)
        column_count_match = actual_cc >= expected_cc

        # Si hay muchas columnas extra, verificar que al menos tengan contenido similar
        if actual_cc > expected_cc * 1.5:  # Si hay más del 50% de columnas extra
            col_sim = column_similarity(
                expected_norm.get("columns", []), actual_norm.get("columns", [])
            )
            column_count_match = col_sim >= 0.6  # Al menos 60% de similitud en nombres

    # 3. Verificación adicional: si las filas son muy similares, ser más permisivo
    # Esto simula el juicio "experto" de FLEX
    high_row_similarity = rows_sim >= 0.95

    if high_row_similarity:
        # Si las filas son casi idénticas, relajar otros criterios
        is_correct = rows_match and row_count_match
    else:
        # Criterios normales: filas + estructura básica
        is_correct = (
            rows_match  # Filas similares (criterio principal)
            and row_count_match  # Número de filas dentro de tolerancia
            and column_count_match  # Estructura de columnas flexible
        )

    return 1 if is_correct else 0


def load_json_file(file_path: Path) -> List[Dict[str, Any]]:
    """
    Carga un archivo JSON y retorna su contenido
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error cargando {file_path}: {e}")
        return []


def process_queries_flex() -> Dict[str, List[Dict[str, Union[str, float]]]]:
    """
    Procesa todos los archivos JSON de queries y calcula las métricas FLEX
    """
    results = {"our_agent": [], "baseline_template": [], "baseline_agent_simple": []}

    # Obtener todos los archivos JSON
    json_files = sorted(
        [f for f in QUERIES_DIR.glob("*.json") if f.name.endswith("_unified_comparison.json")]
    )

    print(f"Procesando {len(json_files)} archivos JSON con validación FLEX binaria...")

    for json_file in json_files:
        print(f"Procesando: {json_file.name}")

        data = load_json_file(json_file)

        if not data:
            continue

        # Cada archivo contiene una lista, procesamos cada elemento
        for item in data:
            question_id = item.get("id", "unknown")
            expected = item.get("expected", {})

            # Calcular FLEX para cada agente
            agents = ["our_agent", "baseline_template", "baseline_agent_simple"]

            for agent in agents:
                agent_result = item.get(agent, {})
                flex_score = calculate_flex_match(expected, agent_result)

                results[agent].append(
                    {
                        "question_id": question_id,
                        "file": json_file.name,
                        "question": item.get("question", ""),
                        "flex_score": flex_score,
                    }
                )

    return results


def generate_flex_reports(results: Dict[str, List[Dict[str, Union[str, float]]]]) -> None:
    """
    Genera los reportes JSON con las métricas FLEX
    """
    # Crear directorio de salida si no existe
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for agent, agent_results in results.items():
        # Calcular estadísticas
        total_questions = len(agent_results)

        # Para FLEX binario, calculamos métricas de precisión
        flex_scores = [r["flex_score"] for r in agent_results]

        # Promedio de puntuaciones FLEX (ahora binarias: 0 o 1)
        mean_flex_score = sum(flex_scores) / len(flex_scores) if flex_scores else 0

        # Respuestas correctas (FLEX = 1)
        perfect_answers = sum(1 for score in flex_scores if score == 1)

        # Para binario, good y acceptable son lo mismo que perfect
        good_answers = perfect_answers
        acceptable_answers = perfect_answers

        # Crear reporte
        report = {
            "agent": agent,
            "metric": "FLEX",
            "total_questions": total_questions,
            "accuracy": round(mean_flex_score, 4),
            "correct_answers": perfect_answers,
            "correct_rate": (
                round(perfect_answers / total_questions, 4) if total_questions > 0 else 0
            ),
            "incorrect_answers": total_questions - perfect_answers,
            "incorrect_rate": (
                round((total_questions - perfect_answers) / total_questions, 4)
                if total_questions > 0
                else 0
            ),
            "description": "FLEX - evaluación binaria en equivalencia semántica de contenido",
            "evaluation_criteria": {
                "row_similarity_threshold": 0.85,
                "high_similarity_threshold": 0.95,
                "row_count_tolerance": 0.15,
                "allows_extra_columns": True,
                "prioritizes_content_over_names": True,
            },
            "results": agent_results,
        }

        # Guardar reporte
        output_file = OUTPUT_DIR / f"flex_{agent}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"Reporte FLEX generado: {output_file}")
        print(f"  - {agent}:")
        print(f"    * Tasa de acierto FLEX: {mean_flex_score:.4f}")
        print(
            f"    * Respuestas correctas: {perfect_answers}/{total_questions} ({perfect_answers/total_questions:.2%})"
        )


def main():
    """
    Función principal: procesa los tres niveles (basic, intermediate, advanced)
    """
    global QUERIES_DIR, OUTPUT_DIR

    print("=== Validación FLEX para Text-to-SQL ===")
    print("FLEX: Evaluación binaria enfocada en equivalencia semántica de contenido")

    for level in LEVELS:
        QUERIES_DIR = BASE_DIR / "queries" / level
        OUTPUT_DIR = BASE_DIR / "val_simple" / level

        print(f"\n--- Nivel: {level} ---")
        print(f"Directorio de queries: {QUERIES_DIR}")
        print(f"Directorio de salida: {OUTPUT_DIR}")

        if not QUERIES_DIR.exists():
            print(f"Error: No existe el directorio {QUERIES_DIR}")
            continue

        # Procesar queries y calcular métricas FLEX
        results = process_queries_flex()

        # Generar reportes
        generate_flex_reports(results)

    print("\n=== Validación FLEX completada ===")
    print("\nCaracterísticas de FLEX aplicadas:")
    print("- Evaluación binaria: 1 (correcto) o 0 (incorrecto)")
    print("- Prioridad en contenido de filas sobre nombres de columnas")
    print("- Permite columnas extra si el contenido base coincide")
    print("- Tolerancia del 15% en número de filas (para LIMIT, etc.)")
    print("- Normalización de strings (espacios, capitalización, puntuación)")
    print("- Normalización de números con tolerancia numérica")
    print("- Orden flexible de filas usando conjuntos")
    print("- Criterios más permisivos cuando filas son muy similares (≥95%)")
    print("- Equivalencia semántica enfocada en contenido, no en formato")


if __name__ == "__main__":
    main()
