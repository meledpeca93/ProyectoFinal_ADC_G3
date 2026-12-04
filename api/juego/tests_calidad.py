"""Pruebas de calidad del Buscaminas (paquete 07, Edith Palencia).

Complementan a ``juego/tests.py`` sin modificarlo. Cada prueba indica el caso de la
matriz que cubre (B1-B6, C03, C05-C10, C14) para enlazarla con ``docs/pruebas.md``.

Ejecutar dentro del contenedor:
    docker compose exec api python manage.py test juego.tests_calidad -v 2
"""
import json
import random
from datetime import timedelta
from unittest import expectedFailure, mock

from django.contrib.auth.models import User
from django.test import Client, SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from juego.models import Movimiento, Partida
from juego.services.minas import (
    NIVELES,
    calcular_puntaje,
    construir_tablero,
    descubrir_cascada,
    generar_minas,
    obtener_vecinas,
)
from juego.views import NIVELES_CONFIG, calcular_puntaje_oficial

# Tablero Fácil 8x8 con 10 minas dispersas. Ninguna cae en la zona 3x3 alrededor de (3, 4),
# y un primer clic en (3, 4) no descubre todo el tablero (no gana de inmediato).
MINAS = {
    (0, 1), (0, 6), (1, 3), (2, 0), (2, 7),
    (5, 1), (5, 6), (6, 3), (7, 0), (7, 7),
}
SEGURAS = {(f, c) for f in range(8) for c in range(8)} - MINAS

CLAVES_PUBLICAS = {
    "ok", "partida_id", "estado", "dificultad", "tablero", "banderas",
    "descubiertas", "movimientos", "segundos_restantes", "puntaje", "resultado_url",
}


class MotorCalidadTests(SimpleTestCase):
    """Lógica pura del motor: no usa base de datos."""

    def test_b1_primer_clic_seguro_en_1000_tableros_por_nivel(self):
        """B1 y B2: la casilla del primer clic y sus vecinas nunca son mina; minas exactas."""
        random.seed(20261203)
        rng = random.Random(20261203)
        for nivel, cfg in NIVELES.items():
            filas, columnas, total = cfg["filas"], cfg["columnas"], cfg["minas"]
            esquinas = [(0, 0), (0, columnas - 1), (filas - 1, 0), (filas - 1, columnas - 1)]
            clics = esquinas + [
                (rng.randrange(filas), rng.randrange(columnas)) for _ in range(1000 - len(esquinas))
            ]
            for clic in clics:
                minas = generar_minas(filas, columnas, total, clic)
                self.assertEqual(len(minas), total, f"{nivel}: cantidad de minas")
                self.assertNotIn(clic, minas, f"{nivel}: mina en el primer clic {clic}")
                for vecina in obtener_vecinas(*clic, filas, columnas):
                    self.assertNotIn(vecina, minas, f"{nivel}: mina vecina de {clic}")
                for f, c in minas:
                    self.assertTrue(0 <= f < filas and 0 <= c < columnas)

    def test_b2_tablero_generado_tiene_minas_exactas_y_numeros_coherentes(self):
        """B2: 10, 18 o 30 minas según el nivel y cada número cuenta sus minas vecinas."""
        random.seed(7)
        for nivel, cfg in NIVELES.items():
            filas, columnas = cfg["filas"], cfg["columnas"]
            minas = generar_minas(filas, columnas, cfg["minas"], (filas // 2, columnas // 2))
            tablero = construir_tablero(filas, columnas, minas)
            self.assertEqual(sum(fila.count(-1) for fila in tablero), cfg["minas"], nivel)
            for f in range(filas):
                for c in range(columnas):
                    if (f, c) in minas:
                        continue
                    vecinas = sum(1 for v in obtener_vecinas(f, c, filas, columnas) if v in minas)
                    self.assertEqual(tablero[f][c], vecinas, f"{nivel}: casilla {(f, c)}")

    def test_b3_cascada_se_detiene_en_los_numeros(self):
        """B3: una pared de minas separa el tablero; la cascada no la cruza ni descubre minas."""
        minas = {(0, 3), (1, 3), (2, 3)}
        tablero = construir_tablero(3, 7, minas)
        revelado = descubrir_cascada(1, 0, tablero, set(), minas)
        esperado = {(f, c) for f in range(3) for c in range(3)}
        self.assertEqual(revelado, esperado)
        self.assertFalse(revelado & minas)

    def test_b3_cascada_en_tablero_abierto_descubre_todas_las_seguras(self):
        """B3: con una sola mina en la esquina, desde la esquina opuesta se abre todo lo seguro."""
        minas = {(0, 0)}
        tablero = construir_tablero(5, 5, minas)
        revelado = descubrir_cascada(4, 4, tablero, set(), minas)
        self.assertEqual(revelado, {(f, c) for f in range(5) for c in range(5)} - minas)

    def test_b3_cascada_respeta_casillas_con_bandera(self):
        """B3: la vista pasa descubiertas | banderas; una casilla con bandera no se descubre."""
        minas = {(0, 0)}
        tablero = construir_tablero(5, 5, minas)
        banderas = {(3, 3)}
        revelado = descubrir_cascada(4, 4, tablero, set() | banderas, minas)
        self.assertNotIn((3, 3), revelado)
        self.assertEqual(
            revelado, {(f, c) for f in range(5) for c in range(5)} - minas - banderas
        )

    def test_b3_descubrir_un_numero_solo_revela_esa_casilla(self):
        minas = {(0, 0)}
        tablero = construir_tablero(5, 5, minas)
        self.assertEqual(tablero[0][1], 1)
        self.assertEqual(descubrir_cascada(0, 1, tablero, set(), minas), {(0, 1)})

    def test_c05_catalogo_de_niveles_coincide_con_el_enunciado(self):
        """C05: tablero, minas, tiempo, multiplicador y casillas seguras de cada nivel."""
        esperado = {
            "FACIL": (8, 8, 10, 240, 1.0, 54),
            "NORMAL": (10, 10, 18, 360, 1.5, 82),
            "DIFICIL": (12, 12, 30, 480, 2.0, 114),
        }
        self.assertEqual(set(NIVELES), set(esperado))
        for nivel, (filas, columnas, minas, tiempo, mult, seguras) in esperado.items():
            cfg = NIVELES[nivel]
            self.assertEqual(
                (cfg["filas"], cfg["columnas"], cfg["minas"], cfg["tiempo"], cfg["multiplicador"]),
                (filas, columnas, minas, tiempo, mult),
            )
            self.assertEqual(filas * columnas - minas, seguras)

    def test_c08_puntaje_coincide_con_el_calculo_manual(self):
        """C08: (800 + 3 x segundos restantes) x multiplicador."""
        casos = (
            ("FACIL", 120, 1160),
            ("FACIL", 240, 1520),
            ("FACIL", 0, 800),
            ("NORMAL", 200, 2100),
            ("NORMAL", 360, 2820),
            ("DIFICIL", 300, 3400),
            ("DIFICIL", 480, 4480),
        )
        for nivel, restantes, esperado in casos:
            self.assertEqual(
                calcular_puntaje(restantes, NIVELES[nivel]["multiplicador"]), esperado,
                f"{nivel} con {restantes} s",
            )


class PartidaApiCalidadTests(TestCase):
    """Jugadas, tiempo, privacidad y seguridad a través de las rutas reales."""

    def setUp(self):
        self.usuario = User.objects.create_user("calidad", password="Clave-Segura-123!")
        self.client.force_login(self.usuario)

    # ---------- ayudas ----------
    def _partida(self, usuario=None, descubiertas=(), banderas=(), movimientos=0):
        tablero = construir_tablero(8, 8, set(MINAS))
        return Partida.objects.create(
            usuario=usuario or self.usuario,
            dificultad="FACIL",
            limite_segundos=240,
            movimientos=movimientos,
            estado_juego={
                "filas": 8, "columnas": 8, "minas": 10,
                "descubiertas": [list(x) for x in descubiertas],
                "banderas": [list(x) for x in banderas],
                "tablero": tablero,
                "primer_movimiento": False,
            },
        )

    def _accion(self, partida, numero, tipo, f, c, cliente=None, extra=None):
        cuerpo = {"numero": numero, "tipo": tipo, "f": f, "c": c, **(extra or {})}
        return (cliente or self.client).post(
            reverse("accion_partida", args=[partida.id]),
            json.dumps(cuerpo), content_type="application/json",
        )

    def _estado(self, partida, cliente=None):
        return (cliente or self.client).get(reverse("estado_partida", args=[partida.id]))

    def _envejecer(self, partida, segundos):
        Partida.objects.filter(pk=partida.pk).update(
            inicio_servidor=timezone.now() - timedelta(seconds=segundos)
        )

    # ---------- B4, B5, B6 ----------
    def test_b4_bandera_sobre_casilla_descubierta_es_rechazada(self):
        partida = self._partida(descubiertas={(3, 4)})
        respuesta = self._accion(partida, 1, "BANDERA", 3, 4)
        self.assertEqual(respuesta.status_code, 400)
        partida.refresh_from_db()
        self.assertEqual(partida.movimientos, 0)
        self.assertEqual(partida.estado_juego["banderas"], [])

    def test_b5_no_se_descubre_con_bandera_hasta_quitarla(self):
        partida = self._partida()
        self.assertEqual(self._accion(partida, 1, "BANDERA", 3, 3).status_code, 200)
        rechazada = self._accion(partida, 2, "DESCUBRIR", 3, 3)
        self.assertEqual(rechazada.status_code, 400)
        self.assertEqual(self._accion(partida, 2, "BANDERA", 3, 3).status_code, 200)
        descubierta = self._accion(partida, 3, "DESCUBRIR", 3, 3)
        self.assertEqual(descubierta.status_code, 200)
        self.assertGreater(descubierta.json()["descubiertas"], 0)

    def test_b6_ultima_casilla_segura_gana_y_persiste_el_puntaje(self):
        partida = self._partida(descubiertas=SEGURAS - {(0, 0)})
        respuesta = self._accion(partida, 1, "DESCUBRIR", 0, 0)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json()["estado"], "GANADA")
        partida.refresh_from_db()
        self.assertEqual(partida.estado, "GANADA")
        self.assertIsNotNone(partida.fin_servidor)
        self.assertLessEqual(partida.duracion_segundos, 5)
        restantes = partida.limite_segundos - partida.duracion_segundos
        self.assertEqual(partida.puntaje, calcular_puntaje(restantes, 1.0))
        self.assertGreater(partida.puntaje, 0)

    # ---------- C06: victoria, derrota y bloqueo ----------
    def test_c06_derrota_al_pisar_mina_revela_minas_y_bloquea_acciones(self):
        partida = self._partida()
        respuesta = self._accion(partida, 1, "DESCUBRIR", 0, 1)
        datos = respuesta.json()
        self.assertEqual(datos["estado"], "PERDIDA")
        self.assertEqual(datos["puntaje"], 0)
        self.assertEqual(datos["tablero"][7][7], -1)
        self.assertEqual(self._accion(partida, 2, "DESCUBRIR", 3, 3).status_code, 409)

    def test_accion_tras_la_victoria_responde_409_y_no_cambia_el_puntaje(self):
        partida = self._partida(descubiertas=SEGURAS - {(0, 0)})
        self._accion(partida, 1, "DESCUBRIR", 0, 0)
        partida.refresh_from_db()
        puntaje = partida.puntaje
        self.assertEqual(self._accion(partida, 2, "DESCUBRIR", 3, 3).status_code, 409)
        partida.refresh_from_db()
        self.assertEqual(partida.puntaje, puntaje)
        self.assertEqual(Movimiento.objects.filter(partida=partida).count(), 1)

    # ---------- C07, C09: tiempo del servidor ----------
    def test_c07_tiempo_agotado_en_consulta_de_estado(self):
        partida = self._partida()
        self._envejecer(partida, 241)
        datos = self._estado(partida).json()
        self.assertEqual(datos["estado"], "TIEMPO_AGOTADO")
        self.assertEqual(datos["puntaje"], 0)
        self.assertEqual(datos["segundos_restantes"], 0)
        partida.refresh_from_db()
        self.assertEqual(partida.estado, "TIEMPO_AGOTADO")

    def test_c07_jugada_tardia_responde_409_y_no_se_registra(self):
        partida = self._partida()
        self._envejecer(partida, 241)
        respuesta = self._accion(partida, 1, "DESCUBRIR", 3, 3)
        self.assertEqual(respuesta.status_code, 409)
        partida.refresh_from_db()
        self.assertEqual(partida.estado, "TIEMPO_AGOTADO")
        self.assertEqual(partida.movimientos, 0)

    def test_c09_recargar_no_reinicia_el_reloj_ni_crea_otra_partida(self):
        partida = self._partida()
        self._envejecer(partida, 100)
        primera = self._estado(partida).json()
        segunda = self._estado(partida).json()
        self.assertTrue(137 <= primera["segundos_restantes"] <= 140)
        self.assertLessEqual(segunda["segundos_restantes"], primera["segundos_restantes"])
        reanudada = self.client.post(
            reverse("nueva_partida"), json.dumps({"nivel": "FACIL"}), content_type="application/json"
        ).json()
        self.assertEqual(reanudada["partida_id"], str(partida.id))
        self.assertEqual(Partida.objects.filter(usuario=self.usuario).count(), 1)

    # ---------- C10: idempotencia ----------
    def test_c10_bandera_repetida_es_idempotente(self):
        partida = self._partida()
        primera = self._accion(partida, 1, "BANDERA", 3, 3)
        segunda = self._accion(partida, 1, "BANDERA", 3, 3)
        self.assertEqual(primera.json(), segunda.json())
        partida.refresh_from_db()
        self.assertEqual(partida.movimientos, 1)
        self.assertEqual(len(partida.estado_juego["banderas"]), 1)
        self.assertEqual(Movimiento.objects.filter(partida=partida).count(), 1)

    def test_c10_mismo_numero_con_otra_jugada_responde_409(self):
        partida = self._partida()
        self._accion(partida, 1, "DESCUBRIR", 3, 3)
        conflicto = self._accion(partida, 1, "DESCUBRIR", 4, 4)
        self.assertEqual(conflicto.status_code, 409)
        partida.refresh_from_db()
        self.assertEqual(partida.movimientos, 1)

    def test_secuencia_saltada_responde_409(self):
        partida = self._partida()
        self.assertEqual(self._accion(partida, 5, "DESCUBRIR", 3, 3).status_code, 409)
        partida.refresh_from_db()
        self.assertEqual(partida.movimientos, 0)

    # ---------- validaciones de entrada ----------
    def test_entradas_invalidas_responden_400(self):
        partida = self._partida()
        url = reverse("accion_partida", args=[partida.id])
        self.assertEqual(self.client.post(url, "no es json", content_type="application/json").status_code, 400)
        self.assertEqual(self._accion(partida, 1, "DESCUBRIR", 8, 0).status_code, 400)
        self.assertEqual(self._accion(partida, 1, "DESCUBRIR", -1, 0).status_code, 400)
        self.assertEqual(self._accion(partida, 1, "TRAMPA", 3, 3).status_code, 400)
        cuerpo = json.dumps({"numero": 1, "tipo": "DESCUBRIR", "f": "3", "c": 3})
        self.assertEqual(self.client.post(url, cuerpo, content_type="application/json").status_code, 400)
        partida.refresh_from_db()
        self.assertEqual(partida.movimientos, 0)

    def test_el_servidor_ignora_minas_y_puntaje_enviados_por_el_cliente(self):
        partida = self._partida()
        respuesta = self._accion(
            partida, 1, "DESCUBRIR", 3, 3,
            extra={"minas": [[3, 3]], "puntaje": 99999, "estado": "GANADA", "semilla": 1},
        )
        self.assertEqual(respuesta.status_code, 200)
        partida.refresh_from_db()
        self.assertEqual(partida.estado, "EN_CURSO")
        self.assertEqual(partida.puntaje, 0)
        self.assertEqual(construir_tablero(8, 8, set(MINAS)), partida.estado_juego["tablero"])

    def test_nueva_partida_valida_el_nivel_y_el_metodo(self):
        url = reverse("nueva_partida")
        self.assertEqual(
            self.client.post(url, json.dumps({"nivel": "EXTREMO"}), content_type="application/json").status_code, 400
        )
        self.assertEqual(self.client.post(url, "{", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.get(url).status_code, 405)

    # ---------- privacidad de las respuestas ----------
    @mock.patch("juego.views.generar_minas", return_value=set(MINAS))
    def test_respuesta_publica_no_filtra_minas_mientras_la_partida_esta_activa(self, _generar):
        """Equivale a la captura de red sin posiciones de minas."""
        creada = self.client.post(
            reverse("nueva_partida"), json.dumps({"nivel": "FACIL"}), content_type="application/json"
        )
        self.assertNotIn(-1, [x for fila in creada.json()["tablero"] for x in fila])
        partida = Partida.objects.get(pk=creada.json()["partida_id"])
        respuesta = self._accion(partida, 1, "DESCUBRIR", 3, 4)
        datos = respuesta.json()
        self.assertEqual(datos["estado"], "EN_CURSO")
        self.assertTrue(set(datos) <= CLAVES_PUBLICAS)
        valores = [x for fila in datos["tablero"] for x in fila]
        self.assertNotIn(-1, valores)
        for f, c in MINAS:
            self.assertIsNone(datos["tablero"][f][c])
        texto = respuesta.content.decode()
        for prohibido in ("estado_juego", "semilla", "primer_movimiento"):
            self.assertNotIn(prohibido, texto)
        self.assertNotIn(-1, [x for fila in self._estado(partida).json()["tablero"] for x in fila])

    # ---------- C03: privacidad entre usuarios ----------
    def test_c03_partida_ajena_responde_404_en_todas_las_rutas(self):
        partida = self._partida()
        intruso = Client()
        intruso.force_login(User.objects.create_user("intruso", password="Clave-Segura-123!"))
        self.assertEqual(self._estado(partida, intruso).status_code, 404)
        self.assertEqual(self._accion(partida, 1, "DESCUBRIR", 3, 3, cliente=intruso).status_code, 404)
        self.assertEqual(
            intruso.post(reverse("abandonar_partida", args=[partida.id])).status_code, 404
        )
        self.assertEqual(intruso.get(reverse("resultado_partida", args=[partida.id])).status_code, 404)
        partida.refresh_from_db()
        self.assertEqual(partida.estado, "EN_CURSO")
        self.assertEqual(partida.movimientos, 0)

    def test_visitante_sin_sesion_es_enviado_al_acceso(self):
        partida = self._partida()
        anonimo = Client()
        for respuesta in (
            anonimo.post(reverse("nueva_partida"), "{}", content_type="application/json"),
            anonimo.get(reverse("estado_partida", args=[partida.id])),
            anonimo.get(reverse("pantalla_juego")),
        ):
            self.assertEqual(respuesta.status_code, 302)
            self.assertIn("login", respuesta["Location"])

    # ---------- seguridad ----------
    def test_los_post_exigen_token_csrf(self):
        cliente = Client(enforce_csrf_checks=True)
        cliente.force_login(self.usuario)
        respuesta = cliente.post(
            reverse("nueva_partida"), json.dumps({"nivel": "FACIL"}), content_type="application/json"
        )
        self.assertEqual(respuesta.status_code, 403)
        self.assertEqual(Partida.objects.count(), 0)

    def test_cierre_de_sesion_solo_por_post(self):
        self.assertEqual(self.client.get(reverse("cuentas:logout")).status_code, 405)
        self.assertEqual(self.client.post(reverse("cuentas:logout")).status_code, 302)
        self.assertEqual(self.client.get(reverse("pantalla_juego")).status_code, 302)

    # ---------- C14: usuarios simultáneos ----------
    def test_c14_dos_usuarios_no_mezclan_sus_partidas(self):
        otro_usuario = User.objects.create_user("segundo", password="Clave-Segura-123!")
        otro = Client()
        otro.force_login(otro_usuario)
        mia = self._partida()
        suya = self._partida(usuario=otro_usuario)
        self.assertNotEqual(mia.id, suya.id)
        self._accion(mia, 1, "BANDERA", 3, 3)
        self._accion(suya, 1, "DESCUBRIR", 3, 4, cliente=otro)
        self.assertEqual(self._estado(mia).json()["banderas"], 0 + 1)
        self.assertEqual(self._estado(suya, otro).json()["banderas"], 0)
        self.assertEqual(self._estado(mia).json()["descubiertas"], 0)
        self.assertGreater(self._estado(suya, otro).json()["descubiertas"], 0)

    def test_c14_una_sola_partida_activa_por_usuario(self):
        url = reverse("nueva_partida")
        cuerpo = json.dumps({"nivel": "FACIL"})
        primera = self.client.post(url, cuerpo, content_type="application/json").json()
        segunda = self.client.post(url, cuerpo, content_type="application/json").json()
        self.assertEqual(primera["partida_id"], segunda["partida_id"])
        self.assertEqual(Partida.objects.filter(usuario=self.usuario, estado="EN_CURSO").count(), 1)

    # ---------- coherencia del catálogo entre módulos ----------
    def test_c05_los_dos_catalogos_de_niveles_coinciden(self):
        for clave, cfg in NIVELES_CONFIG.items():
            motor = NIVELES[clave.upper()]
            self.assertEqual(
                (cfg["filas"], cfg["columnas"], cfg["minas"], cfg["limite_segundos"], cfg["multiplicador"]),
                (motor["filas"], motor["columnas"], motor["minas"], motor["tiempo"], motor["multiplicador"]),
            )

    @expectedFailure
    def test_hallazgo_puntaje_guardado_y_puntaje_oficial_difieren_con_decimales(self):
        """HALLAZGO: ``finalizar_partida`` usa ``calcular_puntaje`` (int, trunca) y la pantalla
        de resultado de demostración usa ``calcular_puntaje_oficial`` (round).
        Con multiplicador 1.5 y segundos restantes impares, como 103 (1663.5), dan 1663 y 1664.
        Cuando el equipo unifique el redondeo, esta prueba pasará de "fallo esperado" a "éxito
        inesperado": entonces se quita el decorador ``@expectedFailure``.
        """
        restantes = 103
        guardado = calcular_puntaje(restantes, NIVELES["NORMAL"]["multiplicador"])
        oficial = calcular_puntaje_oficial("GANADA", "normal", 360 - restantes)
        self.assertEqual(guardado, oficial)
