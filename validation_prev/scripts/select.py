#!/usr/bin/env python3
"""Selecciona al azar un subconjunto de queries por nivel de dificultad.

Lee los archivos JSON desde INPUT_DIR/<nivel> y copia una muestra aleatoria
(NUM_BASIC / NUM_INTERMEDIATE / NUM_ADVANCED) hacia OUTPUT_DIR/<nivel>.
Cada nivel usa su propia semilla para que la selección sea reproducible.
"""

from __future__ import annotations

import random
import shutil
from pathlib import Path

# --- Configuración global -------------------------------------------------

INPUT_DIR = Path(
    "/home/naflg/GithubProjects/tesismaestriauni-launcher/train-procurement/validation/queries"
)
OUTPUT_DIR = Path(
    "/home/naflg/GithubProjects/tesismaestriauni-launcher/train-procurement/validation_prev/queries"
)

# Cantidad de queries a seleccionar por nivel
NUM_BASIC = 12
NUM_INTERMEDIATE = 10
NUM_ADVANCED = 40

# Semillas por nivel (reproducibilidad)
SEED_BASIC = 23
SEED_INTERMEDIATE = 23
SEED_ADVANCED = 23

# nombre_nivel -> (cantidad, semilla)
LEVELS: dict[str, tuple[int, int]] = {
    "basic": (NUM_BASIC, SEED_BASIC),
    "intermediate": (NUM_INTERMEDIATE, SEED_INTERMEDIATE),
    "advanced": (NUM_ADVANCED, SEED_ADVANCED),
}

# Limpia el directorio de salida de cada nivel antes de copiar
CLEAN_OUTPUT = True


# --- Lógica --------------------------------------------------------------


def select_level(level: str, num: int, seed: int) -> list[Path]:
    src_dir = INPUT_DIR / level
    dst_dir = OUTPUT_DIR / level

    if not src_dir.is_dir():
        raise FileNotFoundError(f"No existe el directorio de entrada: {src_dir}")

    candidates = sorted(src_dir.glob("*.json"))
    if not candidates:
        print(f"[{level}] sin archivos .json en {src_dir}")
        return []

    if num > len(candidates):
        print(f"[{level}] se pidieron {num} pero solo hay {len(candidates)}; " f"se copian todos")
        chosen = candidates
    else:
        rng = random.Random(seed)
        chosen = rng.sample(candidates, num)

    chosen = sorted(chosen)

    if CLEAN_OUTPUT and dst_dir.exists():
        shutil.rmtree(dst_dir)
    dst_dir.mkdir(parents=True, exist_ok=True)

    for path in chosen:
        shutil.copy2(path, dst_dir / path.name)

    print(f"[{level}] {len(chosen)} archivos -> {dst_dir}")
    for path in chosen:
        print(f"    {path.name}")

    return chosen


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for level, (num, seed) in LEVELS.items():
        total += len(select_level(level, num, seed))
    print(f"\nTotal seleccionado: {total}")


if __name__ == "__main__":
    main()
