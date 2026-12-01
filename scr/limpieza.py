
import pandas as pd

ENTRADA = "vuelos.csv"
SALIDA = "vuelos_limpios.csv"

COLUMNAS = ["fecha_consulta", "fuente", "origen", "destino", "fecha_vuelo", "aerolinea",
            "precio", "moneda", "hora_salida", "hora_llegada", "duracion_min", "escalas"]

# Kiwi y Google Flights llaman distinto a algunas aerolineas: se deja un unico nombre
AEROLINEAS = {
    "austrian": "Austrian Airlines",
    "iberia airlines": "Iberia",
    "klm royal dutch airlines": "KLM",
    "swiss international air lines": "SWISS",
    "tap portugal": "TAP Air Portugal",
    "tap air portugal": "TAP Air Portugal",
}


def normalizar_aerolinea(valor):
    if pd.isna(valor):
        return ""
    # Kiwi separa las aerolineas con " / " y Google con ", "
    nombres = []
    for parte in str(valor).replace("/", ",").split(","):
        nombre = parte.strip()
        nombre = AEROLINEAS.get(nombre.lower(), nombre)
        if nombre != "" and nombre not in nombres:
            nombres.append(nombre)
    return " / ".join(nombres)


def leer_fecha(columna):
    # El scraper escribe 2026-11-15, pero si el CSV se guarda con Excel queda 15/11/2026
    iso = pd.to_datetime(columna, format="ISO8601", errors="coerce")
    excel = pd.to_datetime(columna[iso.isna()], dayfirst=True, errors="coerce")
    return iso.fillna(excel)


def descartar(df, condicion, motivo):
    # se queda con las filas que cumplen la condicion y dice cuantas ha quitado
    quitadas = len(df) - condicion.sum()
    if quitadas > 0:
        print("Descartados", quitadas, "vuelos por", motivo)
    return df[condicion].copy()


def limpiar(df):
    df = df[COLUMNAS].copy()

    df["fecha_consulta"] = leer_fecha(df["fecha_consulta"])
    df["fecha_vuelo"] = leer_fecha(df["fecha_vuelo"])
    # Excel tambien quita el cero de las horas (9:25)
    df["hora_salida"] = pd.to_datetime(df["hora_salida"], format="%H:%M", errors="coerce")
    df["hora_llegada"] = pd.to_datetime(df["hora_llegada"], format="%H:%M", errors="coerce")
    df["aerolinea"] = df["aerolinea"].apply(normalizar_aerolinea)

    df = descartar(df, df["precio"] > 0, "no tener precio")
    df = descartar(df, df["fecha_vuelo"].notna(), "fecha de vuelo no valida")
    df = descartar(df, df["hora_salida"].notna() & df["hora_llegada"].notna(), "hora no valida")
    df = descartar(df, df["aerolinea"] != "", "no tener aerolinea")
    df = descartar(df, df["duracion_min"] > 0, "duracion no valida")
    # La fecha de consulta no cuenta: el mismo vuelo con otro precio si se conserva
    df = descartar(df, ~df.duplicated(subset=COLUMNAS[1:]), "estar repetidos")

    df["fecha_consulta"] = df["fecha_consulta"].dt.strftime("%Y-%m-%d %H:%M")
    df["fecha_vuelo"] = df["fecha_vuelo"].dt.strftime("%Y-%m-%d")
    df["hora_salida"] = df["hora_salida"].dt.strftime("%H:%M")
    df["hora_llegada"] = df["hora_llegada"].dt.strftime("%H:%M")

    df["mas_de_un_dia"] = df["duracion_min"] >= 24 * 60
    return df


if __name__ == "__main__":
    original = pd.read_csv(ENTRADA, sep=";")
    limpio = limpiar(original)
    limpio.to_csv(SALIDA, sep=";", index=False, encoding="utf-8-sig")
    print("Vuelos originales:", len(original))
    print("Vuelos limpios:", len(limpio))
    print("Guardado en", SALIDA)
