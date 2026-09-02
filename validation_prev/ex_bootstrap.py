#!/usr/bin/env python3
"""
Script de Bootstrapping para Análisis de Validación

Este script realiza bootstrapping estadístico de los resultados de validación
para generar intervalos de confianza y estadísticas robustas de los modelos.
"""

import json
import random
from pathlib import Path
from typing import Any, Dict, List

import numpy as np

# Variables globales de configuración
SAMPLES = 2000
BASE_DIR = Path(__file__).parent
LEVELS = ["basic", "intermediate", "advanced"]

# Se sobrescriben en cada iteración de main() según el nivel procesado
VALUES_DIR = BASE_DIR / "val_simple" / "basic"
OUTPUT_DIR = BASE_DIR / "val_bootstrap" / "basic"

# Archivos de entrada y salida
INPUT_FILES = {
    "baseline_agent_simple": "ex_baseline_agent_simple.json",
    "baseline_template": "ex_baseline_template.json",
    "our_agent": "ex_our_agent.json",
}

OUTPUT_FILES = {
    "baseline_agent_simple": "ex_bootstrap_baseline_agent_simple.json",
    "baseline_template": "ex_bootstrap_baseline_template.json",
    "our_agent": "ex_bootstrap_our_agent.json",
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
    Extrae los scores EX de los resultados de validación.

    Args:
        data: Diccionario con datos de validación

    Returns:
        Lista de scores (0 o 1)
    """
    scores = []
    if "results" in data:
        for result in data["results"]:
            if "ex_score" in result:
                scores.append(result["ex_score"])
    return scores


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
    original_data: Dict[str, Any],
    bootstrap_stats: Dict[str, float],
    bootstrap_accuracies: List[float],
) -> Dict[str, Any]:
    """
    Crea el reporte completo de bootstrap.

    Args:
        original_data: Datos originales de validación
        bootstrap_stats: Estadísticas generales de bootstrap
        bootstrap_accuracies: Lista completa de accuracies bootstrap

    Returns:
        Diccionario con el reporte completo
    """
    return {
        "agent": original_data.get("agent", "unknown"),
        "metric": original_data.get("metric", "EX"),
        "original_stats": {
            "total_questions": original_data.get("total_questions", 0),
            "correct_answers": original_data.get("correct_answers", 0),
            "accuracy": original_data.get("accuracy", 0.0),
        },
        "bootstrap_config": {"samples": SAMPLES, "method": "sampling_with_replacement"},
        "bootstrap_statistics": bootstrap_stats,
        "bootstrap_samples": bootstrap_accuracies[
            :100
        ],  # Solo primeras 100 muestras para no sobrecargar
        "description": f"Bootstrap analysis con {SAMPLES} muestras - {original_data.get('description', '')}",
    }


def process_agent_data(agent_name: str) -> None:
    """
    Procesa los datos de un agente específico y genera el reporte bootstrap.

    Args:
        agent_name: Nombre del agente a procesar
    """
    print(f"Procesando {agent_name}...")

    # Cargar datos originales
    input_file = VALUES_DIR / INPUT_FILES[agent_name]
    data = load_validation_data(input_file)

    if not data:
        print(f"Error: No se pudieron cargar datos para {agent_name}")
        return

    # Extraer scores
    scores = extract_scores(data)
    if not scores:
        print(f"Error: No se encontraron scores para {agent_name}")
        return

    print(f"  - Encontrados {len(scores)} scores")
    print(f"  - Accuracy original: {sum(scores)/len(scores):.4f}")

    # Realizar bootstrap
    print(f"  - Generando {SAMPLES} muestras bootstrap...")
    bootstrap_accuracies = bootstrap_sample(scores, SAMPLES)

    # Calcular estadísticas
    bootstrap_stats = calculate_bootstrap_statistics(bootstrap_accuracies)

    # Crear reporte
    report = create_bootstrap_report(data, bootstrap_stats, bootstrap_accuracies)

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
    Función principal que ejecuta el análisis bootstrap para todos los agentes,
    en los tres niveles (basic, intermediate, advanced).
    """
    global VALUES_DIR, OUTPUT_DIR

    print("=== BOOTSTRAP ANALYSIS FOR VALIDATION DATA ===")
    print(f"Configuración:")
    print(f"  - Muestras bootstrap: {SAMPLES}")

    for level in LEVELS:
        VALUES_DIR = BASE_DIR / "val_simple" / level
        OUTPUT_DIR = BASE_DIR / "val_bootstrap" / level

        print(f"\n--- Nivel: {level} ---")
        print(f"  - Directorio de entrada: {VALUES_DIR}")
        print(f"  - Directorio de salida: {OUTPUT_DIR}")
        print()

        if not VALUES_DIR.exists():
            print(f"Error: No existe el directorio {VALUES_DIR}")
            continue

        # Verificar que exista el directorio de salida
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

        # Procesar cada agente
        for agent_name in INPUT_FILES.keys():
            process_agent_data(agent_name)
            print()

    print("=== ANÁLISIS BOOTSTRAP COMPLETADO ===")


if __name__ == "__main__":
    # Establecer semilla para reproducibilidad
    random.seed(21)
    np.random.seed(21)

    main()
