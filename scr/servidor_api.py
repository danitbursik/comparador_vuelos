import os
import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)

CARPETA = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(CARPETA, "vuelos.db")

COLUMNAS = [
    "fecha_consulta", "fuente", "origen", "destino", "fecha_vuelo",
    "aerolinea", "precio", "moneda", "hora_salida", "hora_llegada",
    "duracion_min", "escalas", "mas_de_un_dia"
]


def conectar_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def inicializar_db():
    with conectar_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vuelos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fecha_consulta TEXT NOT NULL,
                fuente TEXT NOT NULL,
                origen TEXT NOT NULL,
                destino TEXT NOT NULL,
                fecha_vuelo TEXT NOT NULL,
                aerolinea TEXT NOT NULL,
                precio REAL NOT NULL,
                moneda TEXT NOT NULL,
                hora_salida TEXT NOT NULL,
                hora_llegada TEXT NOT NULL,
                duracion_min INTEGER NOT NULL,
                escalas INTEGER NOT NULL,
                mas_de_un_dia INTEGER NOT NULL,
                UNIQUE(
                    fecha_consulta, fuente, origen, destino, fecha_vuelo,
                    aerolinea, precio, hora_salida, hora_llegada,
                    duracion_min, escalas
                )
            )
        """)
        conn.commit()


@app.route("/vuelos", methods=["POST"])
def guardar_vuelos():
    datos = request.get_json(silent=True)

    if not isinstance(datos, list) or len(datos) == 0:
        return jsonify({"error": "Se esperaba una lista JSON no vacía de vuelos"}), 400

    insertados = 0
    ignorados = 0

    sql = """
        INSERT OR IGNORE INTO vuelos (
            fecha_consulta, fuente, origen, destino, fecha_vuelo,
            aerolinea, precio, moneda, hora_salida, hora_llegada,
            duracion_min, escalas, mas_de_un_dia
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    try:
        with conectar_db() as conn:
            cursor = conn.cursor()
            for v in datos:
                # Comprobamos que el registro tiene todas las columnas esperadas
                if not all(c in v for c in COLUMNAS):
                    return jsonify({"error": "Faltan campos obligatorios en uno o más registros"}), 400

                valores = (
                    str(v["fecha_consulta"]),
                    str(v["fuente"]),
                    str(v["origen"]),
                    str(v["destino"]),
                    str(v["fecha_vuelo"]),
                    str(v["aerolinea"]),
                    float(v["precio"]),
                    str(v["moneda"]),
                    str(v["hora_salida"]),
                    str(v["hora_llegada"]),
                    int(v["duracion_min"]),
                    int(v["escalas"]),
                    1 if v["mas_de_un_dia"] else 0,
                )
                cursor.execute(sql, valores)
                if cursor.rowcount == 1:
                    insertados += 1
                else:
                    ignorados += 1
            conn.commit()
    except Exception as e:
        return jsonify({"error": f"Error al guardar en base de datos: {e}"}), 500

    return jsonify({
        "mensaje": "Datos procesados correctamente",
        "recibidos": len(datos),
        "insertados": insertados,
        "ignorados_duplicados": ignorados
    }), 201


@app.route("/vuelos", methods=["GET"])
def consultar_vuelos():
    # Filtros opcionales por URL: ?origen=VLC&destino=VIE&fuente=kiwi
    filtros = []
    parametros = []

    for campo in ["origen", "destino", "fuente", "fecha_vuelo"]:
        valor = request.args.get(campo)
        if valor:
            filtros.append(f"{campo} = ?")
            parametros.append(valor)

    sql = "SELECT * FROM vuelos"
    if filtros:
        sql += " WHERE " + " AND ".join(filtros)
    sql += " ORDER BY fecha_consulta DESC, precio ASC"

    with conectar_db() as conn:
        filas = conn.execute(sql, parametros).fetchall()

    resultado = [dict(fila) for fila in filas]
    return jsonify({"total": len(resultado), "vuelos": resultado}), 200


if __name__ == "__main__":
    inicializar_db()
    print(f"Base de datos lista en: {DB_PATH}")
    app.run(host="127.0.0.1", port=5000, debug=False)