from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from juego.models import Partida
from .services import (
    obtener_estadisticas_jugador,
    obtener_mejores_resultados,
    obtener_clasificacion,
)

Usuario = get_user_model()


class PruebasValidacionEstadisticas(TestCase):

    def setUp(self):
        self.usuario = Usuario.objects.create_user(
            username="validacion_principal"
        )
        self.fecha = timezone.now()

    def crear_partida(
        self, usuario=None, dificultad="FACIL",
        estado="GANADA", puntaje=1000,
        duracion=60, fecha=None
    ):
        limites = {
            "FACIL": 240,
            "NORMAL": 360,
            "DIFICIL": 480,
        }

        return Partida.objects.create(
            usuario=usuario or self.usuario,
            dificultad=dificultad,
            estado=estado,
            puntaje=puntaje,
            duracion_segundos=duracion,
            limite_segundos=limites[dificultad],
            fin_servidor=fecha or self.fecha,
        )

    def test_paginacion_historial(self):
        for i in range(12):
            self.crear_partida(puntaje=1000 + i)

        self.client.force_login(self.usuario)

        primera = self.client.get(reverse("historial"))
        segunda = self.client.get(
            reverse("historial"), {"page": 2}
        )

        self.assertEqual(primera.status_code, 200)
        self.assertEqual(segunda.status_code, 200)
        self.assertEqual(len(primera.context["partidas"]), 10)
        self.assertEqual(len(segunda.context["partidas"]), 2)
        self.assertTrue(primera.context["partidas"].has_next())
        self.assertTrue(segunda.context["partidas"].has_previous())

    def test_estadisticas_con_victorias(self):
        self.crear_partida(puntaje=1500, duracion=60)
        self.crear_partida(puntaje=1200, duracion=80)
        self.crear_partida(
            estado="PERDIDA", puntaje=0, duracion=100
        )
        self.crear_partida(
            estado="ABANDONADA", puntaje=0, duracion=40
        )

        resumen = obtener_estadisticas_jugador(self.usuario)

        self.assertEqual(resumen["total_partidas"], 4)
        self.assertEqual(resumen["victorias"], 2)
        self.assertEqual(resumen["derrotas"], 2)
        self.assertEqual(resumen["porcentaje_victorias"], 50)
        self.assertEqual(resumen["tiempo_promedio"], 70)
        self.assertEqual(resumen["puntaje_maximo"], 1500)

    def test_excluir_partidas_en_curso(self):
        self.crear_partida()
        self.crear_partida(estado="EN_CURSO")

        resumen = obtener_estadisticas_jugador(self.usuario)

        self.assertEqual(resumen["total_partidas"], 1)

        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("historial"))

        self.assertEqual(len(respuesta.context["partidas"]), 1)

    def test_mejores_resultados_por_dificultad(self):
        self.crear_partida(puntaje=1000)
        facil = self.crear_partida(puntaje=1500)
        normal = self.crear_partida(
            dificultad="NORMAL", puntaje=2000
        )
        dificil = self.crear_partida(
            dificultad="DIFICIL", puntaje=3000
        )
        self.crear_partida(
            estado="PERDIDA", puntaje=9999
        )

        mejores = obtener_mejores_resultados(self.usuario)

        self.assertEqual(mejores["FACIL"], facil)
        self.assertEqual(mejores["NORMAL"], normal)
        self.assertEqual(mejores["DIFICIL"], dificil)

    def test_clasificacion_solo_victorias(self):
        ganada = self.crear_partida(puntaje=1000)

        for estado in (
            "PERDIDA", "ABANDONADA",
            "TIEMPO_AGOTADO", "EN_CURSO"
        ):
            self.crear_partida(
                estado=estado, puntaje=9999
            )

        self.assertEqual(
            list(obtener_clasificacion("FACIL")), [ganada]
        )

    def test_una_posicion_por_jugador(self):
        self.crear_partida(puntaje=1000)
        mejor = self.crear_partida(puntaje=2000)

        resultados = list(obtener_clasificacion("FACIL"))

        self.assertEqual(len(resultados), 1)
        self.assertEqual(resultados[0], mejor)

    def test_limite_top_10_y_orden_por_puntaje(self):
        for i in range(12):
            usuario = Usuario.objects.create_user(
                username=f"ranking_{i}"
            )
            self.crear_partida(
                usuario=usuario, puntaje=1000 + i
            )

        resultados = list(obtener_clasificacion("FACIL"))

        self.assertEqual(len(resultados), 10)
        self.assertEqual(
            [p.puntaje for p in resultados],
            list(range(1011, 1001, -1))
        )

    def test_desempate_por_duracion(self):
        otro = Usuario.objects.create_user(
            username="jugador_rapido"
        )

        lenta = self.crear_partida(
            puntaje=1500, duracion=100
        )
        rapida = self.crear_partida(
            usuario=otro, puntaje=1500, duracion=50
        )

        self.assertEqual(
            list(obtener_clasificacion("FACIL")),
            [rapida, lenta]
        )

    def test_desempate_por_fecha(self):
        otro = Usuario.objects.create_user(
            username="jugador_antiguo"
        )

        reciente = self.crear_partida(
            puntaje=1500, duracion=60,
            fecha=self.fecha
        )
        antigua = self.crear_partida(
            usuario=otro, puntaje=1500, duracion=60,
            fecha=self.fecha - timedelta(days=1)
        )

        self.assertEqual(
            list(obtener_clasificacion("FACIL")),
            [antigua, reciente]
        )

    def test_clasificacion_con_tres_jugadores(self):
        for i in range(3):
            usuario = Usuario.objects.create_user(
                username=f"podio_{i}"
            )
            self.crear_partida(
                usuario=usuario, puntaje=1000 + i
            )

        respuesta = self.client.get(
            reverse("clasificacion"),
            {"dificultad": "FACIL"}
        )

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(len(respuesta.context["resultados"]), 3)

        for i in range(3):
            self.assertContains(respuesta, f"podio_{i}")

    def test_clasificacion_global_pagina_y_muestra_la_posicion_propia(self):
        self.crear_partida(usuario=self.usuario, puntaje=999, duracion=65)
        usuario_sin_marca = Usuario.objects.create_user(username="sin_victoria_facil")
        self.crear_partida(usuario=usuario_sin_marca, dificultad="NORMAL")

        for i in range(11):
            usuario = Usuario.objects.create_user(username=f"global_{i}")
            self.crear_partida(usuario=usuario, puntaje=1000 + i)

        self.client.force_login(self.usuario)
        url = reverse("clasificacion")
        primera = self.client.get(url, {"nivel": "facil"})
        segunda = self.client.get(url, {"nivel": "facil", "page": 2})

        self.assertEqual(primera.context["mi_marca"]["puesto"], 12)
        self.assertContains(primera, "#12")
        self.assertContains(primera, "01:05")
        self.assertNotContains(primera, usuario_sin_marca.username)
        self.assertEqual(
            [fila.get("puesto") for fila in segunda.context["pagina"]],
            [11, 12, None],
        )
        self.assertContains(segunda, usuario_sin_marca.username)
        self.assertContains(segunda, "Sin marca")


    def test_posicion_propia_sin_marca_en_el_nivel_predeterminado(self):
        self.client.force_login(self.usuario)
        respuesta = self.client.get(reverse("clasificacion"))

        self.assertEqual(respuesta.context["dificultad_actual"], "NORMAL")
        self.assertContains(respuesta, "Sin puesto")
        self.assertContains(respuesta, 'class="mi-emblema"')
        self.assertContains(respuesta, "Mejor puntaje (Normal)")
