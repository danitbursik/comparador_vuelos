import os
import sys
import subprocess

CARPETA = os.path.dirname(os.path.abspath(__file__))

PASOS = [
    ("ADQUISICIÓN DE DATOS", "scraper_vuelos.py"),
    ("LIMPIEZA DE DATOS", "limpieza.py"),
    ("TRANSMISIÓN Y ALMACENAMIENTO", "transmision.py"),
]


def ejecutar_flujo():
    for titulo, script in PASOS:
        print(f"\n=== {titulo} ===")
        ruta_script = os.path.join(CARPETA, script)
        subprocess.run([sys.executable, ruta_script], cwd=CARPETA, check=True)

    print("\nProceso completo finalizado correctamente.")


if __name__ == "__main__":
    ejecutar_flujo()