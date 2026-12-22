"""Página web para registrar y ver las vacaciones del equipo.

Para ejecutarla:  python app.py
Luego abre:       http://127.0.0.1:5000
"""

import calendar
import os
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, url_for

app = Flask(__name__)

# Archivo donde se guardan los datos. Se crea solo la primera vez.
# La variable de entorno VACACIONES_DB permite usar otra ubicación.
app.config["BASE_DATOS"] = os.environ.get(
    "VACACIONES_DB", Path(__file__).parent / "vacaciones.db"
)

LARGO_MAXIMO_NOMBRE = 80
DURACION_MAXIMA_DIAS = 365  # evita errores de tipeo, como poner 2062 en vez de 2026
ANIO_MINIMO, ANIO_MAXIMO = 2000, 2100
CANTIDAD_COLORES = 8  # colores definidos en static/estilos.css

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]
DIAS_SEMANA = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


# ---------- Base de datos ----------

def conectar():
    """Abre la base de datos y crea la tabla si todavía no existe."""
    conexion = sqlite3.connect(app.config["BASE_DATOS"])
    conexion.row_factory = sqlite3.Row  # permite escribir fila["nombre"]
    conexion.execute(
        """
        CREATE TABLE IF NOT EXISTS vacaciones (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre  TEXT NOT NULL,
            inicio  TEXT NOT NULL,  -- formato AAAA-MM-DD
            termino TEXT NOT NULL   -- formato AAAA-MM-DD
        )
        """
    )
    return conexion


def buscar_vacaciones(desde, hasta):
    """Devuelve las vacaciones que tocan algún día entre `desde` y `hasta`."""
    with closing(conectar()) as conexion:
        filas = conexion.execute(
            "SELECT * FROM vacaciones WHERE inicio <= ? AND termino >= ? "
            "ORDER BY inicio, nombre",
            (hasta.isoformat(), desde.isoformat()),
        ).fetchall()

    return [
        {
            "id": fila["id"],
            "nombre": fila["nombre"],
            "inicio": date.fromisoformat(fila["inicio"]),
            "termino": date.fromisoformat(fila["termino"]),
            "color": color_de(fila["nombre"]),
        }
        for fila in filas
    ]


def guardar_vacacion(nombre, inicio, termino):
    with closing(conectar()) as conexion, conexion:
        conexion.execute(
            "INSERT INTO vacaciones (nombre, inicio, termino) VALUES (?, ?, ?)",
            (nombre, inicio.isoformat(), termino.isoformat()),
        )


# ---------- Validación ----------

def leer_fecha(texto):
    """Convierte 'AAAA-MM-DD' en una fecha, o devuelve None si no es válida."""
    try:
        fecha = date.fromisoformat(texto)
    except ValueError:
        return None
    return fecha if ANIO_MINIMO <= fecha.year <= ANIO_MAXIMO else None


def validar(nombre, inicio, termino):
    """Devuelve una lista de errores. Si está vacía, los datos son correctos."""
    errores = []

    if not nombre:
        errores.append("Escribe el nombre de la persona.")
    elif len(nombre) > LARGO_MAXIMO_NOMBRE:
        errores.append(f"El nombre no puede superar {LARGO_MAXIMO_NOMBRE} caracteres.")

    if inicio is None:
        errores.append("La fecha de inicio no es válida.")
    if termino is None:
        errores.append("La fecha de término no es válida.")
    if errores:
        return errores

    if termino < inicio:
        return ["La fecha de término no puede ser anterior a la de inicio."]
    if (termino - inicio).days + 1 > DURACION_MAXIMA_DIAS:
        return [f"El período supera {DURACION_MAXIMA_DIAS} días. Revisa el año."]

    # La misma persona no puede tener dos vacaciones que se crucen.
    for otra in buscar_vacaciones(inicio, termino):
        if otra["nombre"].casefold() == nombre.casefold():
            errores.append(
                f"{otra['nombre']} ya tiene vacaciones del "
                f"{otra['inicio']:%d-%m-%Y} al {otra['termino']:%d-%m-%Y}."
            )
    return errores


# ---------- Calendario ----------

def color_de(nombre):
    """Asigna siempre el mismo número de color a la misma persona."""
    return sum(nombre.casefold().encode("utf-8")) % CANTIDAD_COLORES


def leer_mes(texto):
    """Convierte 'AAAA-MM' en el primer día del mes. Si no es válido, usa el actual."""
    return leer_fecha(f"{texto}-01") or date.today().replace(day=1)


def mostrar_pagina(mes, errores=(), formulario=None, aviso=None):
    # Semanas completas de lunes a domingo, con días del mes anterior y siguiente.
    semanas = calendar.Calendar().monthdatescalendar(mes.year, mes.month)
    vacaciones = buscar_vacaciones(semanas[0][0], semanas[-1][-1])

    dias = [
        [
            {
                "fecha": dia,
                "del_mes": dia.month == mes.month,
                "ausentes": [v for v in vacaciones if v["inicio"] <= dia <= v["termino"]],
            }
            for dia in semana
        ]
        for semana in semanas
    ]
    ultimo_dia = mes.replace(day=calendar.monthrange(mes.year, mes.month)[1])

    return render_template(
        "index.html",
        titulo_mes=f"{MESES[mes.month - 1]} {mes.year}",
        mes=mes,
        mes_anterior=mes - timedelta(days=1),
        mes_siguiente=ultimo_dia + timedelta(days=1),
        hoy=date.today(),
        dias_semana=DIAS_SEMANA,
        semanas=dias,
        vacaciones_del_mes=[
            v for v in vacaciones if v["inicio"] <= ultimo_dia and v["termino"] >= mes
        ],
        errores=errores,
        formulario=formulario or {},
        aviso=aviso,
        largo_maximo=LARGO_MAXIMO_NOMBRE,
    )


# ---------- Páginas ----------

@app.get("/")
def inicio():
    avisos = {"guardado": "Vacaciones registradas.", "eliminado": "Registro eliminado."}
    return mostrar_pagina(
        leer_mes(request.args.get("mes", "")),
        aviso=avisos.get(request.args.get("aviso")),
    )


@app.post("/registrar")
def registrar():
    # split + join quita los espacios sobrantes: "  Ana   Soto " -> "Ana Soto"
    nombre = " ".join(request.form.get("nombre", "").split())
    fecha_inicio = leer_fecha(request.form.get("inicio", ""))
    fecha_termino = leer_fecha(request.form.get("termino", ""))

    errores = validar(nombre, fecha_inicio, fecha_termino)
    if errores:
        mes = leer_mes(request.form.get("mes", ""))
        return mostrar_pagina(mes, errores, request.form), 400

    guardar_vacacion(nombre, fecha_inicio, fecha_termino)
    # Redirigir evita que se registre dos veces al recargar la página.
    return redirect(url_for("inicio", mes=f"{fecha_inicio:%Y-%m}", aviso="guardado"))


@app.post("/eliminar/<int:id_vacacion>")
def eliminar(id_vacacion):
    with closing(conectar()) as conexion, conexion:
        borradas = conexion.execute(
            "DELETE FROM vacaciones WHERE id = ?", (id_vacacion,)
        ).rowcount
    if not borradas:
        abort(404)
    mes = leer_mes(request.form.get("mes", ""))
    return redirect(url_for("inicio", mes=f"{mes:%Y-%m}", aviso="eliminado"))


if __name__ == "__main__":
    # 127.0.0.1 significa que solo se puede abrir desde este mismo computador.
    app.run(host="127.0.0.1", port=5000)
