#!/usr/bin/env python3
"""
Script de Resumen Final para Validaciones Text-to-SQL

Recorre los reportes de bootstrap generados por ex_bootstrap.py, flex_bootstrap.py,
ex_all.py y flex_all.py (en val_bootstrap/<nivel>) y arma un cuadro resumen por
agente y métrica con: accuracy original, media bootstrap ± desviación estándar,
e intervalo de confianza al 95%.

El resumen se guarda en FINAL_RESULT_DIR como summary.md (tabla legible) y
summary.json (datos completos), y también se imprime en consola.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

# --- Configuración global ---------------------------------------------------

BASE_DIR = Path(__file__).parent
BOOTSTRAP_DIR = BASE_DIR / "val_bootstrap"
FINAL_RESULT_DIR = BASE_DIR / "final_result"

# Niveles a incluir en el resumen (el orden define el orden de las tablas)
LEVELS = ["all", "basic", "intermediate", "advanced"]

LEVEL_LABELS = {
    "all": "Todos los niveles (combinado)",
    "basic": "Basic",
    "intermediate": "Intermediate",
    "advanced": "Advanced",
}

# Métricas a incluir
METRICS = ["ex", "flex"]
METRIC_LABELS = {"ex": "EX", "flex": "FLEX"}

# Agentes a incluir, en el orden en que aparecen en la tabla
AGENTS = ["our_agent", "baseline_agent_simple", "baseline_template"]
AGENT_LABELS = {
    "our_agent": "our_agent",
    "baseline_agent_simple": "baseline_agent_simple",
    "baseline_template": "baseline_template",
}


# --- Lógica ------------------------------------------------------------------

def load_bootstrap_report(level: str, metric: str, agent: str) -> Optional[Dict[str, Any]]:
    path = BOOTSTRAP_DIR / level / f"{metric}_bootstrap_{agent}.json"
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def collect_summary() -> Dict[str, Dict[str, Dict[str, Optional[Dict[str, Any]]]]]:
    """
    Arma la estructura: summary[level][metric][agent] = {
        accuracy, bootstrap_mean, bootstrap_std, ci_95
    }
    """
    summary: Dict[str, Dict[str, Dict[str, Optional[Dict[str, Any]]]]] = {}

    for level in LEVELS:
        summary[level] = {}
        for metric in METRICS:
            summary[level][metric] = {}
            for agent in AGENTS:
                report = load_bootstrap_report(level, metric, agent)
                if report is None:
                    summary[level][metric][agent] = None
                    continue

                stats = report.get("bootstrap_statistics", {})
                summary[level][metric][agent] = {
                    "accuracy": report.get("original_stats", {}).get("accuracy"),
                    "bootstrap_mean": stats.get("mean"),
                    "bootstrap_std": stats.get("std"),
                    "ci_95": stats.get("confidence_interval_95"),
                }

    return summary


def fmt_num(value: Optional[float]) -> str:
    return f"{round(value, 3):.3f}" if value is not None else "N/A"


def fmt_ci(ci: Optional[list]) -> str:
    if not ci:
        return "N/A"
    return f"[{round(ci[0], 3):.3f}, {round(ci[1], 3):.3f}]"


def render_level_table(level: str, level_data: Dict[str, Dict[str, Optional[Dict[str, Any]]]]) -> str:
    lines = [f"## {LEVEL_LABELS.get(level, level)}", ""]
    lines.append("| Agente | Métrica | Accuracy | Bootstrap mean ± std | IC 95% |")
    lines.append("|---|---|---|---|---|")

    for agent in AGENTS:
        for metric in METRICS:
            entry = level_data.get(metric, {}).get(agent)
            if entry is None:
                lines.append(
                    f"| {AGENT_LABELS[agent]} | {METRIC_LABELS[metric]} | N/A | N/A | N/A |"
                )
                continue

            accuracy = fmt_num(entry["accuracy"])
            mean_std = f"{fmt_num(entry['bootstrap_mean'])} ± {fmt_num(entry['bootstrap_std'])}"
            ci = fmt_ci(entry["ci_95"])

            lines.append(
                f"| {AGENT_LABELS[agent]} | {METRIC_LABELS[metric]} | {accuracy} | {mean_std} | {ci} |"
            )

    lines.append("")
    return "\n".join(lines)


def render_markdown(summary: Dict[str, Dict[str, Dict[str, Optional[Dict[str, Any]]]]]) -> str:
    parts = [
        "# Resumen Final de Validaciones Text-to-SQL",
        "",
        "Accuracy original, media bootstrap (2000 muestras) ± desviación estándar,",
        "e intervalo de confianza al 95%, por agente, métrica y nivel.",
        "",
    ]
    for level in LEVELS:
        parts.append(render_level_table(level, summary[level]))

    return "\n".join(parts)


def main() -> None:
    print("=== GENERANDO RESUMEN FINAL DE VALIDACIONES ===")
    print(f"Directorio de entrada: {BOOTSTRAP_DIR}")
    print(f"Directorio de salida: {FINAL_RESULT_DIR}")
    print()

    summary = collect_summary()

    FINAL_RESULT_DIR.mkdir(parents=True, exist_ok=True)

    # JSON completo
    json_path = FINAL_RESULT_DIR / "summary.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    print(f"Resumen JSON guardado en: {json_path}")

    # Markdown legible
    markdown = render_markdown(summary)
    md_path = FINAL_RESULT_DIR / "summary.md"
    with md_path.open("w", encoding="utf-8") as f:
        f.write(markdown)
    print(f"Resumen Markdown guardado en: {md_path}")

    print()
    print(markdown)

    print("=== RESUMEN FINAL COMPLETADO ===")


if __name__ == "__main__":
    main()
