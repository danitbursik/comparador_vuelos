import os
import sys
import pandas as pd
import requests

CARPETA = os.path.dirname(os.path.abspath(__file__))
ENTRADA = os.path.join(CARPETA, "vuelos_limpios.csv")
URL_API = "http://127.0.0.1:5000/vuelos"


def enviar_datos():
    if not os.path.exists(ENTRADA):
        print(f"ERROR: No se encuentra el archivo {ENTRADA}")
        sys.exit(1)

    df = pd.read_csv(ENTRADA, sep=";", encoding="utf-8-sig")

    if df.empty:
        print("AVISO: vuelos_limpios.csv está vacío. No hay datos para transmitir.")
        return

    registros = df.to_dict(orient="records")
    print(f"Enviando {len(registros)} registros a {URL_API}...")

    try:
        respuesta = requests.post(URL_API, json=registros, timeout=30)
        respuesta.raise_for_status()
        resumen = respuesta.json()
        print("Transmisión completada:")
        print(f"  - Recibidos por API: {resumen.get('recibidos')}")
        print(f"  - Insertados nuevos en BD: {resumen.get('insertados')}")
        print(f"  - Ignorados (ya existían): {resumen.get('ignorados_duplicados')}")
    except requests.exceptions.ConnectionError:
        print("ERROR: No se pudo conectar con la API. Asegúrate de tener servidor_api.py en ejecución.")
        sys.exit(1)
    except requests.exceptions.Timeout:
        print("ERROR: La API tardó demasiado en responder (timeout).")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"ERROR HTTP al transmitir datos: {e} -> {respuesta.text}")
        sys.exit(1)


if __name__ == "__main__":
    enviar_datos()