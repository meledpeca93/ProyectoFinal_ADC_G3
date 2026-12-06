# Arquitectura base del proyecto

## Servicios

El entorno local conecta el navegador en `127.0.0.1:8080` con Caddy (`web:8000`). Caddy reenvía las peticiones dinámicas a Gunicorn y Django en `api:5000` por la red frontend. Django comprueba su salud en su propio `127.0.0.1:8000` y consulta PostgreSQL en `db:5432` por la red backend interna. El despliegue publico requiere un proxy HTTPS externo. Su configuracion definitiva debe verificarse en el servidor Linux.

`web` sirve la aplicación y `db` tiene un mapeo exclusivo de loopback en `127.0.0.1:15432` para DBeaver. Django accede a PostgreSQL por `backend`. Los secretos vienen de `.env` local y Compose usa el nombre `buscaminas_g3`. El [registro de implementación](../Implementacion_realizadas.md) describe los healthchecks y los volúmenes.

## Módulos y propiedad del código

```text
ProyectoFinal_ADC_G3/
├── api/
│   ├── Dockerfile
│   ├── manage.py
│   ├── requirements.txt
│   ├── config/               # settings, rutas y WSGI
│   ├── cuentas/              # Auth y PerfilJugador (Nelsi)
│   ├── juego/                # Partida, Movimiento y motor (Emerson)
│   ├── estadisticas/         # Historial y ranking (Dimas)
│   ├── templates/base.html   # Milton
│   └── static/               # CSS, JS del tablero (Ismael), audio (Kenaliz)
├── web/
│   ├── Dockerfile
│   └── Caddyfile
├── db/
│   └── init.sql
├── docs/
├── compose.yaml
├── .env.example
└── README.md
```

Los modelos y contratos se acuerdan por PR con los responsables de cada módulo.

## Modelos implementados

- User: usuario de Django, nombre de usuario, correo y contrasena protegida mediante hash.
- PerfilJugador: relacion OneToOne con User, alias, volumen_musica, volumen_efectos y silenciado.
- Partida: UUID, usuario, dificultad, estado, inicio_servidor, fin_servidor, limite_segundos, duracion_segundos, puntaje, movimientos y estado_juego JSON privado.
- Movimiento: partida, numero, tipo, datos JSON, creado_en y aceptado.
- Movimiento posee una restriccion de unicidad para partida y numero.
- PerfilJugador posee una restriccion de volumen maximo de 100.
- La creacion de partidas se serializa mediante bloqueo transaccional de la fila del usuario.
- El modelo Partida no declara una restriccion unica parcial para partidas activas.

## Seguridad y concurrencia
Acción autenticada y autorizada contra propietario; `transaction.atomic()` y bloqueo de fila con `select_for_update()` para procesar jugadas; serializar respuesta si `numero` repetido. No exponer las coordenadas privadas de las minas ni los valores de casillas ocultas durante una partida activa. Validar tipos, rangos, estado, turno, CSRF y plazo. Las queries de ranking/estadísticas calculan desde PostgreSQL.

## Principio decisivo
**Navegador propone, Django decide.** JS anima y refleja DTO público, no genera minas ni define puntuación/resultado.
