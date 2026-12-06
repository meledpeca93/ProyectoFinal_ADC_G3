from datetime import timedelta
from copy import deepcopy
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from .models import Partida, Movimiento
from .services.minas import construir_tablero
from .views import finalizar_partida


class PruebasValidacionTiempo(TestCase):

    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            username="validacion_tiempo",
            password="PruebaTemporal123!"
        )
        self.client.force_login(self.usuario)

        respuesta = self.client.post(
            "/inicio-juego/partidas/nueva/",
            {"nivel": "FACIL"},
            content_type="application/json"
        )

        self.assertEqual(respuesta.status_code, 200)

        self.partida = Partida.objects.get(
            id=respuesta.json()["partida_id"]
        )

        self.base = (
            f"/inicio-juego/api/partidas/{self.partida.id}/"
        )

    def accion(self, tipo="DESCUBRIR", fila=3, columna=4):
        return self.client.post(
            self.base + "accion/",
            {
                "numero": 1,
                "tipo": tipo,
                "f": fila,
                "c": columna
            },
            content_type="application/json"
        )

    def agotar_tiempo(self):
        Partida.objects.filter(pk=self.partida.pk).update(
            inicio_servidor=timezone.now() - timedelta(seconds=241)
        )
        self.partida.refresh_from_db()

    def comprobar_rechazo(self, respuesta, tablero_anterior):
        self.assertEqual(respuesta.status_code, 409)
        self.partida.refresh_from_db()

        self.assertEqual(self.partida.estado, "TIEMPO_AGOTADO")
        self.assertEqual(self.partida.puntaje, 0)
        self.assertEqual(self.partida.movimientos, 0)
        self.assertEqual(self.partida.duracion_segundos, 240)
        self.assertEqual(
            self.partida.estado_juego,
            tablero_anterior
        )
        self.assertFalse(
            Movimiento.objects.filter(
                partida=self.partida
            ).exists()
        )

    def test_rechazar_descubrimiento_fuera_de_tiempo(self):
        self.agotar_tiempo()
        anterior = deepcopy(self.partida.estado_juego)

        respuesta = self.accion()

        self.comprobar_rechazo(respuesta, anterior)

    def test_rechazar_bandera_fuera_de_tiempo(self):
        self.agotar_tiempo()
        anterior = deepcopy(self.partida.estado_juego)

        respuesta = self.accion(tipo="BANDERA")

        self.comprobar_rechazo(respuesta, anterior)

    def test_tiempo_agotado_durante_descubrimiento(self):
        anterior = deepcopy(self.partida.estado_juego)
        inicio = self.partida.inicio_servidor

        with patch(
            "juego.views.timezone.now",
            side_effect=[
                inicio + timedelta(seconds=239),
                inicio + timedelta(seconds=240),
                inicio + timedelta(seconds=240)
            ]
        ):
            respuesta = self.accion()

        self.comprobar_rechazo(respuesta, anterior)

    def test_consulta_finaliza_partida_expirada(self):
        self.agotar_tiempo()

        respuesta = self.client.get(self.base + "estado/")

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(
            respuesta.json()["estado"],
            "TIEMPO_AGOTADO"
        )
        self.assertEqual(respuesta.json()["segundos_restantes"], 0)
        self.assertEqual(respuesta.json()["puntaje"], 0)

        self.partida.refresh_from_db()
        self.assertEqual(self.partida.estado, "TIEMPO_AGOTADO")

    def test_victoria_fuera_de_tiempo_sin_puntaje(self):
        self.agotar_tiempo()

        finalizar_partida(self.partida, "GANADA")
        self.partida.refresh_from_db()

        self.assertEqual(self.partida.estado, "TIEMPO_AGOTADO")
        self.assertEqual(self.partida.puntaje, 0)

    def test_victoria_dentro_del_tiempo(self):
        minas = {(0, c) for c in range(8)}
        minas.update({(1, 0), (1, 1)})

        objetivo = (7, 7)

        juego = self.partida.estado_juego
        juego["tablero"] = construir_tablero(8, 8, minas)
        juego["primer_movimiento"] = False
        juego["banderas"] = []
        juego["descubiertas"] = [
            [f, c]
            for f in range(8)
            for c in range(8)
            if (f, c) not in minas and (f, c) != objetivo
        ]

        self.partida.estado_juego = juego
        self.partida.save(update_fields=["estado_juego"])

        instante = self.partida.inicio_servidor + timedelta(seconds=100)

        with patch("juego.views.timezone.now", return_value=instante):
            respuesta = self.accion(fila=7, columna=7)

        self.assertEqual(respuesta.status_code, 200)

        self.partida.refresh_from_db()

        self.assertEqual(self.partida.estado, "GANADA")
        self.assertEqual(self.partida.movimientos, 1)
        self.assertEqual(self.partida.duracion_segundos, 100)
        self.assertEqual(self.partida.puntaje, 1220)

        self.assertEqual(
            Movimiento.objects.filter(partida=self.partida).count(),
            1
        )