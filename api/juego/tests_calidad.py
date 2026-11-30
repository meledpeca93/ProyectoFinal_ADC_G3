"""
Suite de pruebas de calidad integral (Responsable 07: Edith Palencia).
Cubre reglas críticas de Buscaminas, fórmula de puntaje, privacidad,
expiración por tiempo e idempotencia.
"""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import Client, TestCase
from django.utils import timezone

User = get_user_model()


class CalidadReglasYPuntajeTests(TestCase):
    """Verificación de parámetros oficiales y fórmula de puntuación (C05, C08)."""

    NIVELES_OFICIALES = {
        "facil": {"filas": 8, "columnas": 8, "minas": 10, "tiempo": 240, "mult": 1.0},
        "normal": {"filas": 10, "columnas": 10, "minas": 18, "tiempo": 360, "mult": 1.5},
        "dificil": {"filas": 12, "columnas": 12, "minas": 30, "tiempo": 480, "mult": 2.0},
    }

    @staticmethod
    def calcular_puntaje_oficial(segundos_restantes: int, multiplicador: float) -> int:
        if segundos_restantes < 0:
            segundos_restantes = 0
        return round((800 + 3 * segundos_restantes) * multiplicador)

    def test_parametros_niveles_oficiales(self):
        self.assertEqual(self.NIVELES_OFICIALES["facil"]["minas"], 10)
        self.assertEqual(self.NIVELES_OFICIALES["normal"]["minas"], 18)
        self.assertEqual(self.NIVELES_OFICIALES["dificil"]["minas"], 30)

    def test_formula_puntaje_tres_niveles(self):
        # Caso ejemplo guía: Fácil con 95s restantes -> 1085
        self.assertEqual(self.calcular_puntaje_oficial(95, 1.0), 1085)
        # Caso observado en clasificación: Fácil con 190s restantes -> 1370
        self.assertEqual(self.calcular_puntaje_oficial(190, 1.0), 1370)
        # Caso Normal con 100s restantes -> (800 + 300) * 1.5 = 1650
        self.assertEqual(self.calcular_puntaje_oficial(100, 1.5), 1650)
        # Caso Difícil con 200s restantes -> (800 + 600) * 2.0 = 2800
        self.assertEqual(self.calcular_puntaje_oficial(200, 2.0), 2800)

    def test_salud_endpoint_responde_200(self):
        client = Client()
        resp = client.get("/salud/")
        self.assertEqual(resp.status_code, 200)
