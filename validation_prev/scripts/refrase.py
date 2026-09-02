#!/usr/bin/env python3
"""Parafrasea la pregunta ("question") de cada JSON usando un modelo mini de OpenAI.

Recorre INPUT_DIR/<nivel>/*.json, envía el valor de "question" a un modelo
tipo "mini" para obtener una reformulación que conserve el significado, y
sobrescribe esa misma llave con la respuesta. El resultado se guarda en
OUTPUT_DIR/<nivel> (por defecto el mismo directorio, es decir, in-place).
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

# --- Configuración global -------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]  # .../train-procurement
ENV_PATH = BASE_DIR / ".env"

INPUT_DIR = BASE_DIR / "validation_prev" / "queries"
OUTPUT_DIR = BASE_DIR / "validation_prev" / "queries"

LEVELS = ["basic", "intermediate", "advanced"]

MODEL = "gpt-4o-mini"
TEMPERATURE = 0.7
SEED = 42  # reproducibilidad de las llamadas al modelo

MAX_RETRIES = 3
RETRY_DELAY = 2.0  # segundos
REQUEST_SLEEP = 0.3  # pausa entre llamadas para no saturar la API

SYSTEM_PROMPT = (
    "Eres un asistente que parafrasea preguntas en español manteniendo "
    "exactamente el mismo significado y la misma intención de consulta. "
    "No agregues ni quites información, no cambies nombres propios, cifras, "
    "fechas ni términos técnicos. Responde únicamente con la pregunta "
    "parafraseada, sin comillas ni explicaciones adicionales."
)


# --- Lógica ----------------------------------------------------------------

def paraphrase(client: OpenAI, question: str) -> str:
    last_error: Exception | None = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                temperature=TEMPERATURE,
                seed=SEED,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": question},
                ],
            )
            text = (response.choices[0].message.content or "").strip()
            if text:
                return text
            raise ValueError("Respuesta vacía del modelo")
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            print(f"    intento {attempt}/{MAX_RETRIES} falló: {exc}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY)
    raise RuntimeError(f"No se pudo parafrasear tras {MAX_RETRIES} intentos") from last_error


def process_file(client: OpenAI, src_path: Path, dst_path: Path) -> int:
    with src_path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    items = data if isinstance(data, list) else [data]
    updated = 0
    for item in items:
        if isinstance(item, dict) and "question" in item:
            original = item["question"]
            item["question"] = paraphrase(client, original)
            updated += 1
            time.sleep(REQUEST_SLEEP)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    with dst_path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return updated


def process_level(client: OpenAI, level: str) -> None:
    src_dir = INPUT_DIR / level
    dst_dir = OUTPUT_DIR / level

    if not src_dir.is_dir():
        print(f"[{level}] no existe {src_dir}, se omite")
        return

    files = sorted(src_dir.glob("*.json"))
    print(f"[{level}] {len(files)} archivos en {src_dir}")

    for path in files:
        dst_path = dst_dir / path.name
        print(f"  - {path.name}")
        updated = process_file(client, path, dst_path)
        print(f"    {updated} pregunta(s) parafraseada(s)")


def main() -> None:
    load_dotenv(ENV_PATH)
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(f"OPENAI_API_KEY no encontrada (revisar {ENV_PATH})")

    client = OpenAI(api_key=api_key)

    for level in LEVELS:
        process_level(client, level)


if __name__ == "__main__":
    main()
