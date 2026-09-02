#!/usr/bin/env python3
"""
Script principal para ejecutar todas las validaciones en orden
Ejecuta secuencialmente:
1. ex_validation.py - Validación EX (Exact Match)
2. flex_validation.py - Validación FLEX (Flexible Exact Match)
3. ex_bootstrap.py - Bootstrapping para métricas EX
4. flex_bootstrap.py - Bootstrapping para métricas FLEX
5. ex_all.py - Bootstrapping EX combinado (todos los niveles)
6. flex_all.py - Bootstrapping FLEX combinado (todos los niveles)
7. final_result.py - Cuadro resumen final (accuracy, media bootstrap e IC 95%)
"""

import subprocess
import sys
import time
from pathlib import Path


def run_script(script_name: str, description: str) -> bool:
    """
    Ejecuta un script de Python y maneja los errores

    Args:
        script_name: Nombre del script a ejecutar
        description: Descripción del script para mostrar en logs

    Returns:
        True si el script se ejecutó exitosamente, False en caso contrario
    """
    script_path = Path(__file__).parent / script_name

    if not script_path.exists():
        print(f"❌ Error: No se encontró el script {script_name}")
        return False

    print(f"\n{'='*60}")
    print(f"🚀 Ejecutando: {description}")
    print(f"📁 Script: {script_name}")
    print(f"{'='*60}")

    start_time = time.time()

    try:
        # Ejecutar el script usando el mismo intérprete de Python
        result = subprocess.run(
            [sys.executable, str(script_path)],
            cwd=script_path.parent,
            capture_output=False,  # Mostrar output en tiempo real
            text=True,
        )

        end_time = time.time()
        duration = end_time - start_time

        if result.returncode == 0:
            print(f"\n✅ {description} completado exitosamente")
            print(f"⏱️  Tiempo de ejecución: {duration:.2f} segundos")
            return True
        else:
            print(f"\n❌ {description} falló con código de salida: {result.returncode}")
            print(f"⏱️  Tiempo de ejecución: {duration:.2f} segundos")
            return False

    except Exception as e:
        end_time = time.time()
        duration = end_time - start_time
        print(f"\n💥 Error ejecutando {description}: {e}")
        print(f"⏱️  Tiempo de ejecución: {duration:.2f} segundos")
        return False


def main():
    """
    Función principal que ejecuta todos los scripts de validación en orden
    """
    print("🔬 SISTEMA DE VALIDACIÓN COMPLETO PARA TEXT-TO-SQL")
    print("=" * 60)
    print("Este script ejecutará todas las validaciones en el siguiente orden:")
    print("1. 📊 Validación EX (Exact Match)")
    print("2. 🔄 Validación FLEX (Flexible Exact Match)")
    print("3. 📈 Bootstrapping EX")
    print("4. 📉 Bootstrapping FLEX")
    print("5. 🎯 Bootstrapping EX Combinado (todos los niveles)")
    print("6. 🎯 Bootstrapping FLEX Combinado (todos los niveles)")
    print("7. 📋 Resumen final (cuadro con accuracy, media bootstrap e IC 95%)")
    print("=" * 60)

    # Lista de scripts a ejecutar en orden
    scripts_to_run = [
        # ("./scripts/select.py", "Seleccion de preguntas"),
        ("ex_validation.py", "Validación EX (Exact Match)"),
        ("flex_validation.py", "Validación FLEX (Flexible Exact Match)"),
        ("ex_bootstrap.py", "Bootstrapping para métricas EX"),
        ("flex_bootstrap.py", "Bootstrapping para métricas FLEX"),
        ("ex_all.py", "Bootstrapping EX Combinado (todos los niveles)"),
        ("flex_all.py", "Bootstrapping FLEX Combinado (todos los niveles)"),
        ("final_result.py", "Resumen final (cuadro con accuracy, media e IC 95%)"),
    ]

    # Contadores para estadísticas
    total_scripts = len(scripts_to_run)
    successful_scripts = 0
    failed_scripts = 0

    # Tiempo de inicio total
    total_start_time = time.time()

    # Ejecutar cada script
    for i, (script_name, description) in enumerate(scripts_to_run, 1):
        print(f"\n📋 Paso {i}/{total_scripts}")

        success = run_script(script_name, description)

        if success:
            successful_scripts += 1
        else:
            failed_scripts += 1
            print(
                f"\n⚠️  El script {script_name} falló. ¿Continuar con los siguientes? (s/N): ",
                end="",
            )

            try:
                response = input().strip().lower()
                if response not in ["s", "sí", "si", "y", "yes"]:
                    print("🛑 Ejecución cancelada por el usuario")
                    break
            except KeyboardInterrupt:
                print("\n🛑 Ejecución interrumpida por el usuario")
                break

    # Tiempo total
    total_end_time = time.time()
    total_duration = total_end_time - total_start_time

    # Resumen final
    print(f"\n{'='*60}")
    print("📋 RESUMEN DE EJECUCIÓN")
    print(f"{'='*60}")
    print(f"✅ Scripts exitosos: {successful_scripts}/{total_scripts}")
    print(f"❌ Scripts fallidos: {failed_scripts}/{total_scripts}")
    print(f"⏱️  Tiempo total: {total_duration:.2f} segundos")

    if successful_scripts == total_scripts:
        print("🎉 ¡Todas las validaciones se completaron exitosamente!")
        print("\n📁 Revisa los resultados en:")
        print("   - val_simple/basic/, intermediate/, advanced/ (resultados de validación)")
        print("   - val_bootstrap/basic/, intermediate/, advanced/ (resultados de bootstrapping)")
        print("   - val_bootstrap/all/ (resultados combinados de todos los niveles)")
        print("   - final_result/summary.md, summary.json (cuadro resumen final)")
    else:
        print(
            f"⚠️  {failed_scripts} script(s) fallaron. Revisa los logs anteriores para más detalles."
        )

    print(f"{'='*60}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n🛑 Ejecución interrumpida por el usuario")
        print("👋 ¡Hasta luego!")
    except Exception as e:
        print(f"\n💥 Error inesperado: {e}")
        sys.exit(1)
