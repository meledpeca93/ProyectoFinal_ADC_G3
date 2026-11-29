from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render
from django.utils.dateparse import parse_date

from juego.models import Partida
from .services import (
    DIFICULTADES,
    ESTADOS_FINALIZADOS,
    obtener_estadisticas_jugador,
    obtener_mejores_resultados,
    obtener_clasificacion,
)


@login_required
def historial(request):
    partidas = Partida.objects.filter(
        usuario=request.user,
        estado__in=ESTADOS_FINALIZADOS,
    ).order_by("-inicio_servidor", "-id")

    dificultad = request.GET.get("dificultad", "")
    resultado = request.GET.get("resultado", "")
    fecha = request.GET.get("fecha", "")

    if dificultad in DIFICULTADES:
        partidas = partidas.filter(dificultad=dificultad)

    if resultado in ESTADOS_FINALIZADOS:
        partidas = partidas.filter(estado=resultado)

    try:
        fecha_valida = parse_date(fecha)
    except ValueError:
        fecha_valida = None
    if fecha_valida:
        partidas = partidas.filter(inicio_servidor__date=fecha_valida)

    paginador = Paginator(partidas, 10)
    pagina = paginador.get_page(request.GET.get("page"))

    estadisticas = obtener_estadisticas_jugador(request.user)
    mejores = obtener_mejores_resultados(request.user)

    return render(request, "estadisticas/historial.html", {
        "partidas": pagina,
        "estadisticas": estadisticas,
        "mejores": mejores,
        "filtro_dificultad": dificultad,
        "filtro_resultado": resultado,
        "filtro_fecha": fecha_valida.isoformat() if fecha_valida else "",
    })


def clasificacion(request):
    dificultad = (request.GET.get("nivel") or request.GET.get("dificultad", "FACIL")).upper()

    if dificultad not in DIFICULTADES:
        dificultad = "FACIL"

    resultados = obtener_clasificacion(dificultad)

    return render(request, "estadisticas/clasificacion.html", {
        "resultados": resultados,
        "dificultad_actual": dificultad,
    })
