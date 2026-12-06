from datetime import timedelta
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from juego.models import Partida


class PruebasProteccionPartidas(TestCase):

    def setUp(self):
        self.jugador = get_user_model().objects.create_user(
            username="jugador-proteccion"
        )
        self.client.force_login(self.jugador)
        self.url = reverse("nueva_partida")

        respuesta = self.client.post(
            self.url,
            {"nivel": "FACIL"},
            content_type="application/json",
        )

        self.assertEqual(respuesta.status_code, 200)
        self.partida_id = respuesta.json()["partida_id"]

    def reemplazar(self, partida_id):
        return self.client.post(
            self.url,
            {
                "nivel": "NORMAL",
                "reemplazar": True,
                "partida_actual_id": partida_id,
            },
            content_type="application/json",
        )

    def comprobar_partida_intacta(self):
        partida = Partida.objects.get(pk=self.partida_id)
        self.assertEqual(partida.estado, "EN_CURSO")
        self.assertEqual(partida.dificultad, "FACIL")
        self.assertEqual(
            Partida.objects.filter(usuario=self.jugador).count(),
            1,
        )

    def test_rechazar_reemplazo_sin_identificador(self):
        respuesta = self.client.post(
            self.url,
            {"nivel": "NORMAL", "reemplazar": True},
            content_type="application/json",
        )

        self.assertEqual(respuesta.status_code, 400)
        self.comprobar_partida_intacta()

    def test_rechazar_identificador_incorrecto(self):
        respuesta = self.reemplazar(str(uuid4()))

        self.assertEqual(respuesta.status_code, 409)
        self.comprobar_partida_intacta()

    def test_rechazar_confirmacion_antigua(self):
        primera = self.reemplazar(self.partida_id)
        self.assertEqual(primera.status_code, 200)

        nueva_id = primera.json()["partida_id"]
        self.assertNotEqual(nueva_id, self.partida_id)

        antigua = self.reemplazar(self.partida_id)
        self.assertEqual(antigua.status_code, 409)

        original = Partida.objects.get(pk=self.partida_id)
        nueva = Partida.objects.get(pk=nueva_id)

        self.assertEqual(original.estado, "ABANDONADA")
        self.assertEqual(original.puntaje, 0)
        self.assertEqual(nueva.estado, "EN_CURSO")
        self.assertEqual(nueva.dificultad, "NORMAL")

        self.assertEqual(
            Partida.objects.filter(
                usuario=self.jugador,
                estado="EN_CURSO",
            ).count(),
            1,
        )

        self.assertEqual(
            Partida.objects.filter(usuario=self.jugador).count(),
            2,
        )

    def test_rechazar_reemplazo_de_partida_expirada(self):
        Partida.objects.filter(pk=self.partida_id).update(
            inicio_servidor=timezone.now() - timedelta(seconds=241)
        )

        respuesta = self.reemplazar(self.partida_id)
        self.assertEqual(respuesta.status_code, 409)

        partida = Partida.objects.get(pk=self.partida_id)

        self.assertEqual(partida.estado, "TIEMPO_AGOTADO")
        self.assertEqual(partida.puntaje, 0)
        self.assertEqual(partida.duracion_segundos, 240)

        self.assertEqual(
            Partida.objects.filter(usuario=self.jugador).count(),
            1,
        )

    def test_rechazar_reemplazo_sin_partida_activa(self):
        Partida.objects.filter(pk=self.partida_id).update(
            estado="ABANDONADA",
            fin_servidor=timezone.now(),
            puntaje=0,
        )

        respuesta = self.reemplazar(self.partida_id)
        self.assertEqual(respuesta.status_code, 409)

        partida = Partida.objects.get(pk=self.partida_id)
        self.assertEqual(partida.estado, "ABANDONADA")

        self.assertEqual(
            Partida.objects.filter(usuario=self.jugador).count(),
            1,
        )

        self.assertFalse(
            Partida.objects.filter(
                usuario=self.jugador,
                estado="EN_CURSO",
            ).exists()
        )