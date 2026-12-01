

import requests
import json
import re
import csv
import time
import datetime


RUTAS = [("VLC", "VIE", "2026-11-15"), ("VLC", "JFK", "2026-11-15")]

COLUMNAS = ["fecha_consulta", "fuente", "origen", "destino", "fecha_vuelo", "aerolinea",
            "precio", "moneda", "hora_salida", "hora_llegada", "duracion_min", "escalas"]


# ----------------------- KIWI -------------------------

# [IA]
CONSULTA_KIWI = """query SearchOneWayItinerariesQuery($search: SearchOnewayInput, $filter: ItinerariesFilterInput, $options: ItinerariesOptionsInput) {
  onewayItineraries(search: $search, filter: $filter, options: $options) {
    __typename
    ... on AppError { error: message }
    ... on Itineraries { itineraries { ... on ItineraryOneWay {
      price { amount }
      sector { duration sectorSegments { segment {
        source { localTime station { code } } destination { localTime station { code } } carrier { name } } } } } } }
  }
}"""


def buscar_kiwi(origen, destino, fecha):
    url = "https://api.skypicker.com/umbrella/v2/graphql?featureName=SearchOneWayItinerariesQuery"
    variables = {
        "search": {
            "itinerary": {
                "source": {"ids": ["Station:airport:" + origen]},
                "destination": {"ids": ["Station:airport:" + destino]},
                "outboundDepartureDate": {"start": fecha + "T00:00:00", "end": fecha + "T23:59:59"},
            },
            "passengers": {"adults": 1},
            "cabinClass": {"cabinClass": "ECONOMY", "applyMixedClasses": False},
        },
        "filter": {"transportTypes": ["FLIGHT"]},
        "options": {"sortBy": "PRICE", "currency": "eur", "partner": "skypicker"},
    }


    respuesta = requests.post(url, json={"query": CONSULTA_KIWI, "variables": variables}, timeout=40)
    respuesta.raise_for_status()
    datos = respuesta.json()

    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    filas = []
    for it in datos["data"]["onewayItineraries"]["itineraries"]:
        tramos = it["sector"]["sectorSegments"]

        aerolineas = []
        for t in tramos:
            nombre = t["segment"]["carrier"]["name"]
            if nombre not in aerolineas:
                aerolineas.append(nombre)

        # la hora viene como "2026-11-15T20:35:00": nos quedamos con "20:35"
        salida = tramos[0]["segment"]["source"]["localTime"].split("T")[1][:5]
        llegada = tramos[-1]["segment"]["destination"]["localTime"].split("T")[1][:5]

        fila = {
            "fecha_consulta": ahora,
            "fuente": "kiwi",
            "origen": origen,
            "destino": destino,
            "fecha_vuelo": fecha,
            "aerolinea": " / ".join(aerolineas),
            "precio": float(it["price"]["amount"]),
            "moneda": "EUR",
            "hora_salida": salida,
            "hora_llegada": llegada,
            "duracion_min": it["sector"]["duration"] // 60,  # viene en segundos
            "escalas": len(tramos) - 1,
        }
        filas.append(fila)
    return filas


# ---------------- GOOGLE FLIGHTS (web scraping) ----------------------

def hora_a_texto(h):
    minutos = 0
    if len(h) > 1:
        minutos = h[1]
    return "%02d:%02d" % (h[0], minutos)


def buscar_google(origen, destino, fecha):
    url = "https://www.google.com/travel/flights"
    # [IA]
    parametros = {
        "q": "Flights from " + origen + " to " + destino + " on " + fecha + " one way",
        "hl": "es",
        "curr": "EUR",
    }
    # [IA]
    # Se copio de un navegador que ya habia aceptado las cookies.
    cookies = {"SOCS": "CAESEwgDEgk0ODE3Nzk3MjQaAmVuIAEaBgiA_LyaBg"}

    respuesta = requests.get(url, params=parametros, cookies=cookies, timeout=30)
    respuesta.raise_for_status()

    # Google no ofrece API: los vuelos van dentro de un <script> como una lista JSON anidada.
    # [IA]
    patron = r"AF_initDataCallback\(\{key: 'ds:1',.*?data:(.*?), sideChannel: \{\}\}\);</script>"
    encontrado = re.search(patron, respuesta.text, re.S)
    if encontrado is None:
        raise RuntimeError("No se encuentra la lista de vuelos: Google ha cambiado el formato")
    datos = json.loads(encontrado.group(1))

    ahora = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    filas = []
    # Las posiciones numericas de la lista se averiguaron por prueba y error:
    # datos[2] = vuelos recomendados, datos[3] = resto de vuelos
    for bloque in [datos[2], datos[3]]:
        if bloque is None or len(bloque) == 0:
            continue
        for vuelo in bloque[0]:
            v = vuelo[0]
            tarifa = vuelo[1]
            precio = None
            if tarifa[0]:
                precio = float(tarifa[0][1])
            fila = {
                "fecha_consulta": ahora,
                "fuente": "google_flights",
                "origen": v[3],
                "destino": v[6],
                "fecha_vuelo": "%d-%02d-%02d" % (v[4][0], v[4][1], v[4][2]),
                "aerolinea": ", ".join(v[1]),
                "precio": precio,
                "moneda": "EUR",
                "hora_salida": hora_a_texto(v[5]),
                "hora_llegada": hora_a_texto(v[8]),
                "duracion_min": v[9],
                "escalas": len(v[2]) - 1,
            }
            filas.append(fila)
    return filas


def guardar_csv(filas, nombre_fichero):
    with open(nombre_fichero, "w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(COLUMNAS)
        for fila in filas:
            escritor.writerow([fila[c] for c in COLUMNAS])


if __name__ == "__main__":
    todas = []
    for origen, destino, fecha in RUTAS:
        for nombre, funcion in [("kiwi", buscar_kiwi), ("google_flights", buscar_google)]:
            # hasta 3 intentos: a veces Google devuelve una pagina sin la lista de vuelos
            for intento in range(3):
                try:
                    filas = funcion(origen, destino, fecha)
                    print(nombre, origen, "->", destino, fecha, ":", len(filas), "vuelos")
                    todas = todas + filas
                    break
                except Exception as e:
                    # si una web falla seguimos con las demas para no perder lo ya descargado
                    print("ERROR en", nombre, origen, "->", destino, "(intento", intento + 1, "):", e)
                time.sleep(5)
            time.sleep(5)  # pausa entre peticiones para no saturar los servidores

    guardar_csv(todas, "vuelos.csv")
    print("Guardados", len(todas), "vuelos en vuelos.csv")
