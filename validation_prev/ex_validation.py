#!/usr/bin/env python3
"""
Script para validar métricas EX (Exact Match) para Text-to-SQL
Compara las respuestas de diferentes agentes con las respuestas esperadas
"""

import json
import os
from pathlib import Path
from typing import Any, Dict, List, Union

# Configuración de directorios
BASE_DIR = Path(__file__).parent
LEVELS = ["basic", "intermediate", "advanced"]

# Se sobrescriben en cada iteración de main() según el nivel procesado
QUERIES_DIR = BASE_DIR / "queries" / "basic"
OUTPUT_DIR = BASE_DIR / "val_simple" / "basic"


def normalize_result(result: Dict[str, Any]) -> Dict[str, Any]:
    """
    Normaliza un resultado para comparación ESTRICTAMENTE EXACTA (EX)
    Solo extrae campos relevantes SIN modificar el contenido ni orden
    """
    if not result:
        return {}

    # Extraer campos relevantes SIN modificaciones
    # EX debe ser completamente literal
    normalized = {
        "columns": result.get("columns", []),
        "rows": result.get("rows", []),
        "row_count": result.get("row_count", 0),
        "column_count": result.get("column_count", 0),
    }

    # NO ordenar filas - EX debe respetar el orden exacto
    # NO aplicar ninguna normalización - EX es estrictamente literal

    return normalized


def calculate_exact_match(expected: Dict[str, Any], actual: Dict[str, Any]) -> int:
    """
    Calcula la métrica EX (Exact Match) comparando dos resultados
    Retorna 1 si coinciden EXACTAMENTE (incluyendo orden), 0 si no
    """
    if not expected and not actual:
        return 1
    if not expected or not actual:
        return 0

    expected_norm = normalize_result(expected)
    actual_norm = normalize_result(actual)

    # Comparación completamente literal (fórmula tradicional de EX)
    return 1 if expected_norm == actual_norm else 0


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


def process_queries() -> Dict[str, List[Dict[str, Union[str, int]]]]:
    """
    Procesa todos los archivos JSON de queries y calcula las métricas EX
    """
    results = {"our_agent": [], "baseline_template": [], "baseline_agent_simple": []}

    # Obtener todos los archivos JSON
    json_files = sorted(
        [f for f in QUERIES_DIR.glob("*.json") if f.name.endswith("_unified_comparison.json")]
    )

    print(f"Procesando {len(json_files)} archivos JSON...")

    for json_file in json_files:
        print(f"Procesando: {json_file.name}")

        data = load_json_file(json_file)

        if not data:
            continue

        # Cada archivo contiene una lista, procesamos cada elemento
        for item in data:
            question_id = item.get("id", "unknown")
            expected = item.get("expected", {})

            # Calcular EX para cada agente
            agents = ["our_agent", "baseline_template", "baseline_agent_simple"]

            for agent in agents:
                agent_result = item.get(agent, {})
                ex_score = calculate_exact_match(expected, agent_result)

                results[agent].append(
                    {
                        "question_id": question_id,
                        "file": json_file.name,
                        "question": item.get("question", ""),
                        "ex_score": ex_score,
                    }
                )

    return results


def generate_reports(results: Dict[str, List[Dict[str, Union[str, int]]]]) -> None:
    """
    Genera los reportes JSON con las métricas EX
    """
    # Crear directorio de salida si no existe
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    for agent, agent_results in results.items():
        # Calcular estadísticas
        total_questions = len(agent_results)
        correct_answers = sum(1 for r in agent_results if r["ex_score"] == 1)
        accuracy = correct_answers / total_questions if total_questions > 0 else 0

        # Crear reporte
        report = {
            "agent": agent,
            "metric": "EX",
            "total_questions": total_questions,
            "correct_answers": correct_answers,
            "accuracy": round(accuracy, 4),
            "description": "Exact Match - comparación estrictamente literal",
            "results": agent_results,
        }

        # Guardar reporte
        output_file = OUTPUT_DIR / f"ex_{agent}.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"Reporte generado: {output_file}")
        print(f"  - {agent}: {correct_answers}/{total_questions} ({accuracy:.2%})")


def main():
    """
    Función principal: procesa los tres niveles (basic, intermediate, advanced)
    """
    global QUERIES_DIR, OUTPUT_DIR

    print("=== Validación EX (Exact Match) para Text-to-SQL ===")
    print("EX: Comparación estrictamente literal (fórmula tradicional)")

    for level in LEVELS:
        QUERIES_DIR = BASE_DIR / "queries" / level
        OUTPUT_DIR = BASE_DIR / "val_simple" / level

        print(f"\n--- Nivel: {level} ---")
        print(f"Directorio de queries: {QUERIES_DIR}")
        print(f"Directorio de salida: {OUTPUT_DIR}")

        if not QUERIES_DIR.exists():
            print(f"Error: No existe el directorio {QUERIES_DIR}")
            continue

        # Procesar queries y calcular métricas
        results = process_queries()

        # Generar reportes
        generate_reports(results)

    print("\n=== Validación EX completada ===")
    print("\nCaracterísticas de EX:")
    print("- Comparación completamente literal")
    print("- Respeta el orden exacto de filas y columnas")
    print("- No aplica normalizaciones ni transformaciones")
    print("- Fórmula tradicional: 1 si coincide exactamente, 0 si no")


if __name__ == "__main__":
    main()
