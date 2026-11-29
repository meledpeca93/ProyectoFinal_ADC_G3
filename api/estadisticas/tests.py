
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

    def test_perfil_historial_resultado_y_clasificacion_comparten_partidas(self):
        self.client.force_login(self.usuario1)
        creada = self.client.post(
            reverse("nueva_partida"), {"nivel": "NORMAL"}, content_type="application/json",
        )
        identificador = creada.json()["partida_id"]
        abandono = self.client.post(reverse("abandonar_partida", args=[identificador]))
        resultado = abandono.json()["resultado_url"]
        historial = self.client.get(reverse("historial"), {"fecha": "2026-02-30"})
        self.assertContains(historial, resultado)
        self.assertEqual(self.client.get(resultado).status_code, 200)
        antigua = reverse("resultado_partida", args=[self.partida1.id])
        self.assertNotContains(historial, antigua)
        self.assertEqual(self.client.get(antigua).status_code, 404)

        perfil = self.client.get(reverse("perfil"))
        self.assertContains(
            perfil,
            '<a href="/historial/"><span aria-hidden="true">▥</span> Estadísticas</a>',
            html=True,
        )
        self.assertContains(self.client.get(resultado), 'href="/historial/"')
        resumen = perfil.context["estadisticas"]
        self.assertEqual(resumen["total_partidas"], 2)
        self.assertEqual(resumen["puntaje_maximo"], 1370)
        self.assertEqual(dict(resumen["tiempo_por_nivel"])["Facil"], 50)

        self.client.logout()
        clasificacion = self.client.get(reverse("clasificacion"), {"nivel": "normal"})
        self.assertEqual(clasificacion.status_code, 200)
        self.assertEqual(list(clasificacion.context["resultados"]), [self.partida2])
