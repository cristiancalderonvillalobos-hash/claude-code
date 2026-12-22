"""Pruebas automáticas. Para ejecutarlas:  python -m unittest"""

import tempfile
import unittest
from pathlib import Path

from app import app


class PruebasVacaciones(unittest.TestCase):
    def setUp(self):
        # Cada prueba usa una base de datos temporal, nunca la real.
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        anterior = app.config["BASE_DATOS"]
        self.addCleanup(app.config.update, BASE_DATOS=anterior)
        app.config["BASE_DATOS"] = Path(carpeta.name) / "prueba.db"
        self.cliente = app.test_client()

    def registrar(self, nombre="Ana Ejemplo", inicio="2026-03-10", termino="2026-03-12"):
        return self.cliente.post(
            "/registrar", data={"nombre": nombre, "inicio": inicio, "termino": termino}
        )

    def ver(self, mes="2026-03"):
        return self.cliente.get(f"/?mes={mes}").text

    def test_registra_y_muestra_cada_dia(self):
        self.assertEqual(self.registrar().status_code, 302)
        self.assertEqual(self.ver().count('title="Ana Ejemplo"'), 3)
        self.assertNotIn("Ana Ejemplo", self.ver("2026-05"))

    def test_vacacion_que_cruza_de_anio(self):
        self.registrar(inicio="2026-12-30", termino="2027-01-02")
        self.assertIn("30-12-2026", self.ver("2026-12"))
        self.assertIn("30-12-2026", self.ver("2027-01"))

    def test_un_solo_dia_es_valido(self):
        self.assertEqual(self.registrar(termino="2026-03-10").status_code, 302)

    def test_rechaza_datos_incorrectos(self):
        casos = [
            {"nombre": "   "},
            {"nombre": "x" * 81},
            {"inicio": ""},
            {"termino": "2026-02-30"},
            {"inicio": "2026-03-13"},
            {"termino": "2062-03-12"},
        ]
        for caso in casos:
            with self.subTest(caso):
                respuesta = self.registrar(**caso)
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn('class="errores"', respuesta.text)
        self.assertIn("No hay vacaciones registradas", self.ver())

    def test_rechaza_cruce_de_la_misma_persona(self):
        self.registrar()
        self.assertEqual(self.registrar(nombre=" ana  EJEMPLO ", inicio="2026-03-12",
                                        termino="2026-03-15").status_code, 400)
        self.assertEqual(self.registrar(nombre="Bruno Ficticio").status_code, 302)

    def test_eliminar(self):
        self.registrar()
        self.assertEqual(self.cliente.post("/eliminar/1").status_code, 302)
        self.assertNotIn("Ana Ejemplo", self.ver())
        self.assertEqual(self.cliente.post("/eliminar/1").status_code, 404)

    def test_mes_invalido_y_limites(self):
        for mes in ("", "hola", "2026-13", "2000-01", "2100-12", "9999-12"):
            with self.subTest(mes):
                self.assertEqual(self.cliente.get(f"/?mes={mes}").status_code, 200)

    def test_el_nombre_no_puede_inyectar_html(self):
        self.registrar(nombre="<script>x</script>")
        self.assertNotIn("<script>", self.ver())


if __name__ == "__main__":
    unittest.main()
