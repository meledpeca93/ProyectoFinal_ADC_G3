from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import render

from juego.models import Partida
from .services import (
    obtener_estadisticas_jugador,
    obtener_mejores_resultados,
    obtener_clasificacion,
)


@login_required
def historial(request):
    partidas = Partida.objects.filter(
        usuario=request.user,
        estado__in=["GANADA", "PERDIDA", "TIEMPO_AGOTADO", "ABANDONADA"],
    ).order_by("-inicio_servidor")

    dificultad = request.GET.get("dificultad", "")
    resultado = request.GET.get("resultado", "")
    fecha = request.GET.get("fecha", "")

    if dificultad in ["FACIL", "NORMAL", "DIFICIL"]:
        partidas = partidas.filter(dificultad=dificultad)

    if resultado in ["GANADA", "PERDIDA", "TIEMPO_AGOTADO", "ABANDONADA"]:
        partidas = partidas.filter(estado=resultado)

    if fecha:
        partidas = partidas.filter(inicio_servidor__date=fecha)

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
        "filtro_fecha": fecha,
    })


def clasificacion(request):
    dificultad = request.GET.get("dificultad", "FACIL").upper()

    if dificultad not in ["FACIL", "NORMAL", "DIFICIL"]:
        dificultad = "FACIL"

    resultados = obtener_clasificacion(dificultad)

    return render(request, "estadisticas/clasificacion.html", {
        "resultados": resultados,
        "dificultad_actual": dificultad,
    })