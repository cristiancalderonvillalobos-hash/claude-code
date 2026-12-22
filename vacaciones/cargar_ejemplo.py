"""Agrega vacaciones de personas ficticias para probar la página.

Solo funciona si todavía no hay registros, para no mezclarlas con datos reales.
"""

from datetime import date, timedelta

from app import ANIO_MAXIMO, ANIO_MINIMO, buscar_vacaciones, guardar_vacacion

# (nombre ficticio, día del mes en que empieza, cantidad de días)
EJEMPLOS = [
    ("Ana Ejemplo", 3, 5),
    ("Bruno Ficticio", 6, 10),
    ("Carla Prueba", 14, 7),
    ("Diego Muestra", 24, 12),
]

if buscar_vacaciones(date(ANIO_MINIMO, 1, 1), date(ANIO_MAXIMO, 12, 31)):
    print("Ya hay vacaciones registradas, así que no se agregó nada.")
else:
    for nombre, dia, cantidad in EJEMPLOS:
        inicio = date.today().replace(day=dia)
        guardar_vacacion(nombre, inicio, inicio + timedelta(days=cantidad - 1))
    print(f"Se agregaron {len(EJEMPLOS)} vacaciones de ejemplo.")
