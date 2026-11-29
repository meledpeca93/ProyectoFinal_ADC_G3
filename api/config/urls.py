from django.urls import include, path

from cuentas.views import perfil
from juego.views import inicio_juego, resultado_partida, instrucciones, creditos

from .views import salud

urlpatterns = [
    path("", include("estadisticas.urls")),
    path("", inicio_juego, name="inicio"),
    path("instrucciones/", instrucciones, name="instrucciones"),
    path("cuentas/", include("cuentas.urls")),
    path("perfil/", perfil, name="perfil"),
    path("salud/", salud, name="salud"),
    path("partidas/<uuid:partida_id>/resultado/", resultado_partida, name="resultado_partida"),
    path("inicio-juego/", include("juego.urls")),
    path("creditos/", creditos, name="creditos"),
]
