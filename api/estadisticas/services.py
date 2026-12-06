from django.db.models import (
    Avg,
    Count,
    F,
    Max,
    Q,
    Window,
)
from django.db.models.functions import RowNumber

from juego.models import Partida


# Estados que representan partidas terminadas.
ESTADOS_FINALIZADOS = [
    "GANADA",
    "PERDIDA",
    "TIEMPO_AGOTADO",
    "ABANDONADA",
]

# Dificultades oficiales del Busca Minas.
DIFICULTADES = [
    "FACIL",
    "NORMAL",
    "DIFICIL",
]


def obtener_estadisticas_jugador(usuario, *, por_nivel=False):
    """
    Obtiene las estadísticas generales de un jugador.

    No cuenta partidas que todavía están en curso.
    """

    partidas = Partida.objects.filter(
        usuario=usuario,
        estado__in=ESTADOS_FINALIZADOS,
    )

    resumen = partidas.aggregate(
        total_partidas=Count("id"),
        victorias=Count(
            "id",
            filter=Q(estado="GANADA"),
        ),
        derrotas=Count(
            "id",
            filter=Q(
                estado__in=[
                    "PERDIDA",
                    "TIEMPO_AGOTADO",
                    "ABANDONADA",
                ]
            ),
        ),
        tiempo_promedio=Avg("duracion_segundos"),
        puntaje_maximo=Max("puntaje"),
    )

    total = resumen["total_partidas"] or 0
    victorias = resumen["victorias"] or 0

    porcentaje_victorias = (
        round((victorias / total) * 100, 2)
        if total > 0
        else 0
    )

    resumen["total_partidas"] = total
    resumen["victorias"] = victorias
    resumen["derrotas"] = resumen["derrotas"] or 0
    resumen["tiempo_promedio"] = (
        round(resumen["tiempo_promedio"])
        if resumen["tiempo_promedio"] is not None
        else 0
    )
    resumen["porcentaje_victorias"] = porcentaje_victorias
    if por_nivel:
        promedios = {
            fila["dificultad"]: round(fila["promedio"])
            for fila in partidas.values("dificultad").annotate(
                promedio=Avg("duracion_segundos"),
            )
        }
        resumen["tiempo_por_nivel"] = [
            (nombre, promedios.get(clave))
            for clave, nombre in Partida.DIFICULTADES
        ]

    return resumen


def obtener_mejores_resultados(usuario):
    """
    Obtiene la mejor partida ganada del jugador
    en cada dificultad.
    """

    mejores = {}

    for dificultad in DIFICULTADES:
        partida = (
            Partida.objects.filter(
                usuario=usuario,
                dificultad=dificultad,
                estado="GANADA",
            )
            .order_by(
                "-puntaje",
                "duracion_segundos",
                "fin_servidor",
                "inicio_servidor",
            )
            .first()
        )

        mejores[dificultad] = partida

    return mejores


def obtener_clasificacion(dificultad, *, limite=10):
    """
    Obtiene los mejores resultados de una dificultad hasta el límite indicado.

    Cada usuario aparece una sola vez.
    Solo se consideran partidas ganadas.

    Desempates:
    1. Mayor puntuación.
    2. Menor duración.
    3. Fecha de finalización más antigua.
    """

    dificultad = dificultad.upper()

    if dificultad not in DIFICULTADES:
        return Partida.objects.none()

    mejores_por_usuario = (
        Partida.objects.filter(
            dificultad=dificultad,
            estado="GANADA",
        )
        .annotate(
            posicion_usuario=Window(
                expression=RowNumber(),
                partition_by=[F("usuario_id")],
                order_by=[
                    F("puntaje").desc(),
                    F("duracion_segundos").asc(),
                    F("fin_servidor").asc(nulls_last=True),
                    F("inicio_servidor").asc(),
                    F("id").asc(),
                ],
            )
        )
        .filter(posicion_usuario=1)
    )

    clasificacion = (
        mejores_por_usuario
        .select_related(
            "usuario",
            "usuario__perfil_jugador",
        )
        .order_by(
            "-puntaje",
            "duracion_segundos",
            F("fin_servidor").asc(nulls_last=True),
            "inicio_servidor",
            "id",
        )[:limite]
    )

    return clasificacion
