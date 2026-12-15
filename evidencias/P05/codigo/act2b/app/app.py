import os
import time

import psycopg2
from flask import Flask, request

app = Flask(__name__)

DB = {
    "host": os.getenv("DB_HOST", "db"),
    "dbname": os.getenv("DB_NAME", "visitas"),
    "user": os.getenv("DB_USER", "app"),
    "password": os.getenv("DB_PASSWORD", "app123"),
}


def conectar(intentos=15):
    """Se conecta a PostgreSQL por el nombre de servicio 'db' (DNS interno de Docker)."""
    for _ in range(intentos):
        try:
            return psycopg2.connect(**DB)
        except psycopg2.OperationalError:
            time.sleep(2)
    raise RuntimeError("No se pudo conectar a la base de datos")


def iniciar_bd():
    con = conectar()
    try:
        with con, con.cursor() as cur:
            cur.execute(
                "CREATE TABLE IF NOT EXISTS visitas ("
                "id SERIAL PRIMARY KEY, ip TEXT, fecha TIMESTAMP DEFAULT now())"
            )
    finally:
        con.close()


@app.route("/")
def index():
    con = conectar()
    try:
        with con, con.cursor() as cur:
            cur.execute("INSERT INTO visitas (ip) VALUES (%s)", (request.remote_addr,))
            cur.execute("SELECT count(*) FROM visitas")
            total = cur.fetchone()[0]
            cur.execute("SELECT ip, fecha FROM visitas ORDER BY id DESC LIMIT 5")
            ultimas = cur.fetchall()
    finally:
        con.close()
    filas = "".join(f"<li>{ip} · {fecha:%Y-%m-%d %H:%M:%S}</li>" for ip, fecha in ultimas)
    return (
        "<h1>Contador de visitas</h1>"
        f"<p>Esta página se ha visitado <b>{total}</b> veces.</p>"
        f"<p>Últimas visitas:</p><ul>{filas}</ul>"
        "<p>Flask + PostgreSQL con Docker Compose</p>"
    )


@app.route("/salud")
def salud():
    return "ok"


if __name__ == "__main__":
    iniciar_bd()
    app.run(host="0.0.0.0", port=5000)
