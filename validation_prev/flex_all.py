#!/usr/bin/env python3
"""
Script de Bootstrapping para Análisis de Validación FLEX Combinado (ALL)

Este script realiza bootstrapping estadístico combinando los resultados de validación FLEX
de los tres niveles (basic, intermediate, advanced) para generar intervalos de confianza
y estadísticas robustas de los modelos con todas las preguntas juntas.
"""

import json
import random
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

# Variables globales de configuración
SAMPLES = 2000
BASE_DIR = Path(__file__).parent

# Directorios de entrada (los tres niveles)
VALUES_DIRS = [
    BASE_DIR / "val_simple" / "basic",
    BASE_DIR / "val_simple" / "intermediate",
    BASE_DIR / "val_simple" / "advanced",
]

# Directorio de salida
OUTPUT_DIR = BASE_DIR / "val_bootstrap" / "all"

# Archivos de entrada y salida
INPUT_FILES = {
    "baseline_agent_simple": "flex_baseline_agent_simple.json",
    "baseline_template": "flex_baseline_template.json",
    "our_agent": "flex_our_agent.json",
}

OUTPUT_FILES = {
    "baseline_agent_simple": "flex_bootstrap_baseline_agent_simple.json",
    "baseline_template": "flex_bootstrap_baseline_template.json",
    "our_agent": "flex_bootstrap_our_agent.json",
}


def load_validation_data(file_path: Path) -> Dict[str, Any]:
    """
    Carga los datos de validación desde un archivo JSON.

    Args:
        file_path: Ruta al archivo JSON de validación

    Returns:
        Diccionario con los datos de validación
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"Error al cargar {file_path}: {e}")
        return {}


def extract_scores(data: Dict[str, Any]) -> List[int]:
    """
    Extrae los scores FLEX de los resultados de validación.

    Args:
        data: Diccionario con datos de validación

    Returns:
        Lista de scores (0 o 1)
    """
    scores = []
    if "results" in data:
        for result in data["results"]:
            if "flex_score" in result:
                scores.append(result["flex_score"])
    return scores


def load_combined_scores(agent_name: str) -> tuple[List[int], Dict[str, Any]]:
    """
    Carga y combina los scores FLEX de los tres niveles (basic, intermediate, advanced).

    Args:
        agent_name: Nombre del agente a procesar

    Returns:
        Tupla con (lista de scores combinados, información combinada)
    """
    all_scores = []
    combined_info = {
        "agent": agent_name,
        "metric": "FLEX",
        "levels_processed": [],
        "total_questions_by_level": {},
        "correct_answers_by_level": {},
        "accuracy_by_level": {},
    }

    for values_dir in VALUES_DIRS:
        level_name = values_dir.name  # basic, intermediate, advanced
        input_file = values_dir / INPUT_FILES[agent_name]

        print(f"  - Cargando nivel {level_name}: {input_file}")

        data = load_validation_data(input_file)
        if not data:
            print(f"    ⚠️  No se pudieron cargar datos para {level_name}")
            continue

        scores = extract_scores(data)
        if not scores:
            print(f"    ⚠️  No se encontraron scores para {level_name}")
            continue

        # Agregar scores al conjunto total
        all_scores.extend(scores)

        # Guardar información del nivel
        combined_info["levels_processed"].append(level_name)
        combined_info["total_questions_by_level"][level_name] = len(scores)
        combined_info["correct_answers_by_level"][level_name] = sum(scores)
        combined_info["accuracy_by_level"][level_name] = (
            sum(scores) / len(scores) if scores else 0.0
        )

        print(f"    ✓ {len(scores)} preguntas, accuracy: {sum(scores)/len(scores):.4f}")

    # Calcular estadísticas totales
    combined_info["total_questions"] = len(all_scores)
    combined_info["correct_answers"] = sum(all_scores)
    combined_info["accuracy"] = sum(all_scores) / len(all_scores) if all_scores else 0.0
    combined_info["description"] = (
        f"Análisis FLEX combinado de niveles: {', '.join(combined_info['levels_processed'])}"
    )

    return all_scores, combined_info


def bootstrap_sample(scores: List[int], n_samples: int = SAMPLES) -> List[float]:
    """
    Realiza bootstrapping sobre los scores para generar distribución de accuracies.

    Args:
        scores: Lista de scores originales (0 o 1)
        n_samples: Número de muestras bootstrap a generar

    Returns:
        Lista de accuracies calculadas en cada muestra bootstrap
    """
    bootstrap_accuracies = []
    n_questions = len(scores)

    for _ in range(n_samples):
        # Muestreo con reemplazo
        bootstrap_scores = [random.choice(scores) for _ in range(n_questions)]
        # Calcular accuracy de esta muestra
        accuracy = sum(bootstrap_scores) / len(bootstrap_scores)
        bootstrap_accuracies.append(accuracy)

    return bootstrap_accuracies


def calculate_bootstrap_statistics(bootstrap_accuracies: List[float]) -> Dict[str, float]:
    """
    Calcula estadísticas descriptivas de las muestras bootstrap.

    Args:
        bootstrap_accuracies: Lista de accuracies de las muestras bootstrap

    Returns:
        Diccionario con estadísticas calculadas
    """
    accuracies_array = np.array(bootstrap_accuracies)

    return {
        "mean": float(np.mean(accuracies_array)),
        "std": float(np.std(accuracies_array)),
        "min": float(np.min(accuracies_array)),
        "max": float(np.max(accuracies_array)),
        "median": float(np.median(accuracies_array)),
        "percentile_5": float(np.percentile(accuracies_array, 5)),
        "percentile_25": float(np.percentile(accuracies_array, 25)),
        "percentile_75": float(np.percentile(accuracies_array, 75)),
        "percentile_95": float(np.percentile(accuracies_array, 95)),
        "confidence_interval_95": [
            float(np.percentile(accuracies_array, 2.5)),
            float(np.percentile(accuracies_array, 97.5)),
        ],
    }


def create_bootstrap_report(
    combined_info: Dict[str, Any],
    bootstrap_stats: Dict[str, float],
    bootstrap_accuracies: List[float],
) -> Dict[str, Any]:
    """
    Crea el reporte completo de bootstrap para el análisis FLEX combinado.

    Args:
        combined_info: Información combinada de los tres niveles
        bootstrap_stats: Estadísticas generales de bootstrap
        bootstrap_accuracies: Lista completa de accuracies bootstrap

    Returns:
        Diccionario con el reporte completo
    """
    return {
        "agent": combined_info.get("agent", "unknown"),
        "metric": combined_info.get("metric", "FLEX"),
        "analysis_type": "combined_all_levels",
        "levels_included": combined_info.get("levels_processed", []),
        "original_stats": {
            "total_questions": combined_info.get("total_questions", 0),
            "correct_answers": combined_info.get("correct_answers", 0),
            "accuracy": combined_info.get("accuracy", 0.0),
            "breakdown_by_level": {
                "total_questions": combined_info.get("total_questions_by_level", {}),
                "correct_answers": combined_info.get("correct_answers_by_level", {}),
                "accuracy": combined_info.get("accuracy_by_level", {}),
            },
        },
        "bootstrap_config": {"samples": SAMPLES, "method": "sampling_with_replacement"},
        "bootstrap_statistics": bootstrap_stats,
        "bootstrap_samples": bootstrap_accuracies[
            :100
        ],  # Solo primeras 100 muestras para no sobrecargar
        "description": f"Bootstrap analysis FLEX combinado con {SAMPLES} muestras - {combined_info.get('description', '')}",
        "evaluation_criteria": {
            "metric_type": "FLEX",
            "row_similarity_threshold": 0.85,
            "high_similarity_threshold": 0.95,
            "row_count_tolerance": 0.15,
            "allows_extra_columns": True,
            "prioritizes_content_over_names": True,
            "evaluation_focus": "equivalencia semántica de contenido",
        },
    }


def process_agent_data(agent_name: str) -> None:
    """
    Procesa los datos combinados FLEX de un agente específico y genera el reporte bootstrap.

    Args:
        agent_name: Nombre del agente a procesar
    """
    print(f"Procesando {agent_name} (FLEX combinado - todos los niveles)...")

    # Cargar y combinar datos de los tres niveles
    all_scores, combined_info = load_combined_scores(agent_name)

    if not all_scores:
        print(f"Error: No se pudieron cargar scores FLEX para {agent_name}")
        return

    print(f"  - Total de preguntas FLEX combinadas: {len(all_scores)}")
    print(f"  - Accuracy FLEX combinada: {sum(all_scores)/len(all_scores):.4f}")
    print(f"  - Niveles procesados: {', '.join(combined_info['levels_processed'])}")

    # Realizar bootstrap
    print(f"  - Generando {SAMPLES} muestras bootstrap...")
    bootstrap_accuracies = bootstrap_sample(all_scores, SAMPLES)

    # Calcular estadísticas
    bootstrap_stats = calculate_bootstrap_statistics(bootstrap_accuracies)

    # Crear reporte
    report = create_bootstrap_report(combined_info, bootstrap_stats, bootstrap_accuracies)

    # Guardar reporte
    output_file = OUTPUT_DIR / OUTPUT_FILES[agent_name]
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"  - Reporte guardado en: {output_file}")
        print(
            f"  - Bootstrap mean accuracy: {bootstrap_stats['mean']:.4f} ± {bootstrap_stats['std']:.4f}"
        )
        print(
            f"  - IC 95%: [{bootstrap_stats['confidence_interval_95'][0]:.4f}, {bootstrap_stats['confidence_interval_95'][1]:.4f}]"
        )
    except Exception as e:
        print(f"  - Error al guardar {output_file}: {e}")


def main():
    """
    Función principal que ejecuta el análisis bootstrap FLEX combinado para todos los agentes.
    """
    print("=== BOOTSTRAP ANALYSIS FOR COMBINED FLEX VALIDATION DATA (ALL LEVELS) ===")
    print(f"Configuración:")
    print(f"  - Muestras bootstrap: {SAMPLES}")
    print(f"  - Directorios de entrada:")
    for values_dir in VALUES_DIRS:
        print(f"    * {values_dir}")
    print(f"  - Directorio de salida: {OUTPUT_DIR}")
    print()

    print("Características de FLEX aplicadas:")
    print("- Evaluación binaria: 1 (correcto) o 0 (incorrecto)")
    print("- Prioridad en contenido de filas sobre nombres de columnas")
    print("- Permite columnas extra si el contenido base coincide")
    print("- Tolerancia del 15% en número de filas (para LIMIT, etc.)")
    print("- Normalización de strings (espacios, capitalización, puntuación)")
    print("- Normalización de números con tolerancia numérica")
    print("- Orden flexible de filas usando conjuntos")
    print("- Criterios más permisivos cuando filas son muy similares (≥95%)")
    print("- Equivalencia semántica enfocada en contenido, no en formato")
    print()

    # Verificar que exista el directorio de salida
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Procesar cada agente
    for agent_name in INPUT_FILES.keys():
        process_agent_data(agent_name)
        print()

    print("=== ANÁLISIS BOOTSTRAP FLEX COMBINADO COMPLETADO ===")
    print("Archivos generados:")
    for agent_name, output_file in OUTPUT_FILES.items():
        output_path = OUTPUT_DIR / output_file
        if output_path.exists():
            print(f"  ✓ {output_path}")
        else:
            print(f"  ✗ {output_path} (no generado)")


if __name__ == "__main__":
    # Establecer semilla para reproducibilidad
    random.seed(21)
    np.random.seed(21)

    main()
