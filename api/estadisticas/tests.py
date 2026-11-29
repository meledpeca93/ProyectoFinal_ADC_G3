
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from juego.models import Partida


Usuario = get_user_model()


class PruebasPrivacidadHistorial(TestCase):

    def setUp(self):
        self.usuario1 = Usuario.objects.create_user(
            username="jugador1",
            password="Prueba12345"
        )

        self.usuario2 = Usuario.objects.create_user(
            username="jugador2",
            password="Prueba12345"
        )

        self.partida1 = Partida.objects.create(
            usuario=self.usuario1,
            dificultad="FACIL",
            estado="GANADA",
            limite_segundos=240,
            duracion_segundos=50,
            puntaje=1370
        )

        self.partida2 = Partida.objects.create(
            usuario=self.usuario2,
            dificultad="NORMAL",
            estado="GANADA",
            limite_segundos=360,
            duracion_segundos=80,
            puntaje=1200
        )

    def test_historial_requiere_inicio_sesion(self):
        respuesta = self.client.get(reverse("historial"))

        self.assertEqual(respuesta.status_code, 302)

    def test_usuario_solo_ve_sus_partidas(self):
        self.client.login(
            username="jugador1",
            password="Prueba12345"
        )

        respuesta = self.client.get(reverse("historial"))

        self.assertEqual(respuesta.status_code, 200)

        partidas = respuesta.context["partidas"]

        ids_partidas = [
            partida.id for partida in partidas
        ]

        self.assertIn(self.partida1.id, ids_partidas)
        self.assertNotIn(self.partida2.id, ids_partidas)
