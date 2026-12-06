# Buscaminas - Grupo 3

Proyecto final de Arquitectura de Computadoras de la Universidad Tecnologica de Honduras (UTH).

Aplicacion web de Buscaminas desarrollada con Django, PostgreSQL, Caddy y Docker Compose.

## Integrantes

- Milton Javier Mejía Bardales
- Nelsi Johana García Cerín
- Emerson Ariel Midence
- Ismael Edgardo Funez
- Dimas Hernández
- Kenaliz Ayeska Chávez Servellón
- Edith Palencia
- Melvin Edgardo Peña Caballero

## 1. Funcionalidades

- Registro, inicio y cierre de sesion.
- Perfil de jugador y preferencias de audio.
- Tres niveles de dificultad.
- Primera casilla segura y descubrimiento en cascada.
- Banderas, temporizador y puntuacion controlados por el servidor.
- Recuperacion y sincronizacion de partidas activas.
- Historial privado con filtros y paginacion.
- Clasificacion publica por dificultad.
- Estadisticas individuales.
- Interfaz adaptable a computadoras y dispositivos moviles.
- Musica y efectos de sonido.

## 2. Niveles de dificultad

| Nivel | Tablero | Minas | Tiempo | Multiplicador |
|---|---|---:|---:|---:|
| Facil | 8 x 8 | 10 | 240 s | 1.0 |
| Normal | 10 x 10 | 18 | 360 s | 1.5 |
| Dificil | 12 x 12 | 30 | 480 s | 2.0 |

La puntuacion se calcula en el servidor.
Las partidas sin victoria reciben cero puntos.

## 3. Arquitectura

Navegador -> Caddy -> Gunicorn/Django -> PostgreSQL

| Servicio | Tecnologia | CPU | RAM | PID |
|---|---|---:|---:|---:|
| web | Caddy 2 | 0.50 | 128 MiB | 48 |
| api | Python 3.12 / Django 5.2 | 1.00 | 384 MiB | 64 |
| db | PostgreSQL 16 | 1.00 | 512 MiB | 100 |

Recursos totales configurados: 2.5 CPU, 1 GiB de RAM y 212 PID.

Redes:

- frontend: comunicacion entre Caddy y Django.
- backend: red interna entre Django y PostgreSQL.
- dbeaver_local: acceso local administrativo a PostgreSQL.

Volumenes:

- pgdata: persistencia de la base de datos.
- static: archivos estaticos compartidos.

## 4. Requisitos

- Docker Engine o Docker Desktop.
- Docker Compose v2 o compatible.
- Navegador web moderno.
- Puerto local 8080 disponible.

Las dependencias Python se encuentran fijadas en api/requirements.txt.

## 5. Instalacion local

Crear .env a partir de .env.example si no existe.

En PowerShell:

    if (!(Test-Path .env)) {
        Copy-Item .env.example .env
    }

En Linux:

    test -f .env || cp .env.example .env

Completar POSTGRES_PASSWORD y DJANGO_SECRET_KEY con valores privados, distintos y aleatorios.

Si existe una base de datos inicializada, conservar las credenciales vigentes.

Ejecutar:

    docker compose config --quiet
    docker compose up -d --build
    docker compose ps

Abrir:

- Aplicacion: http://127.0.0.1:8080/
- Salud: http://127.0.0.1:8080/salud/

Django aplica las migraciones y recopila los archivos estaticos durante el arranque.

## 6. Controles del juego

Computadora:

- Clic izquierdo: descubrir casilla.
- Clic derecho: colocar o retirar bandera.

Dispositivos moviles:

- Toque: descubrir casilla.
- Pulsacion larga: colocar o retirar bandera.
- Modo bandera: gestionar banderas mediante toques.

## 7. Administracion

Consultar servicios:

    docker compose ps

Consultar registros:

    docker compose logs --tail=100 db api web

Consultar consumo de recursos:

    docker stats --no-stream

Verificar Django:

    docker compose exec -T api python manage.py check

Ejecutar pruebas automatizadas:

    docker compose exec -T api python manage.py test

Reiniciar un servicio:

    docker compose restart api

Detener el proyecto conservando los datos:

    docker compose down

No utilizar docker compose down -v sobre una base de datos que deba conservarse.

## 8. Respaldo de PostgreSQL

Crear un respaldo en formato personalizado:

    docker compose exec -T db sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc -f /tmp/respaldo_buscaminas.dump'

Copiar el respaldo al equipo anfitrion:

    docker compose cp db:/tmp/respaldo_buscaminas.dump ./respaldo_buscaminas.dump

Verificar el contenido del respaldo:

    docker compose exec -T db pg_restore -l /tmp/respaldo_buscaminas.dump

La restauracion debe verificarse primero en una base de datos aislada para evitar afectar los datos existentes.

Los respaldos deben almacenarse de forma privada y fuera del repositorio.

## 9. Despliegue publico

Dominio configurado:

https://buscaminas.proyectoclasemp.space

El despliegue requiere un servidor Linux con Docker, Docker Compose, configuracion DNS y un proxy HTTPS.

La configuracion externa del proxy, el certificado TLS y las evidencias del servidor deben verificarse con el responsable del despliegue.

El entorno local no publica directamente PostgreSQL ni Django hacia Internet.

## 10. Seguridad

- Autenticacion y autorizacion mediante Django.
- Proteccion CSRF.
- Validacion de acciones en el servidor.
- Control de propiedad de las partidas.
- Bloqueos transaccionales en operaciones criticas.
- Credenciales mediante variables de entorno.
- Red backend interna.
- Usuario sin privilegios root para Django.
- Limites de recursos y healthchecks.

No publicar el archivo .env ni los respaldos de PostgreSQL.

## 11. Documentacion

- docs/ARQUITECTURA.md
- docs/CONTRATOS_API.md
- docs/DISTRIBUCION_EQUIPO.md
- docs/REQUISITOS.md
- Implementacion_realizadas.md
- CREDITOS.md

## 12. Creditos

Proyecto desarrollado por los integrantes del Grupo 3.

Consultar CREDITOS.md para conocer la procedencia de los recursos y docs/DISTRIBUCION_EQUIPO.md para las responsabilidades individuales.

## Validacion final del proyecto

Fecha: 05/12/2026.

- 67 de 67 pruebas automatizadas aprobadas.
- Tiempo de ejecucion: 13.937 segundos.
- Django: 0 problemas detectados.
- PostgreSQL, Django y Caddy: healthy.
- Endpoint de salud: HTTP 200 OK.
- Prueba de carga local: 100 solicitudes, concurrencia de 10.
- Rendimiento: 95.09 solicitudes por segundo.
- Solicitudes fallidas: 0.

### Respaldo y recuperacion

- Respaldo PostgreSQL generado correctamente: 46260 bytes.
- Restauracion en una base independiente: codigo 0.
- Registros originales y restaurados:
  - Usuarios: 4.
  - Perfiles: 4.
  - Partidas: 43.
  - Movimientos: 138.
- Base temporal eliminada correctamente.
- Fallo controlado de Django: HTTP 502.
- Recuperacion manual del servicio: HTTP 200.
- Cantidades de registros conservadas despues del fallo.

### Pendientes de produccion

- Desplegar la version actualizada en el servidor publico.
- Verificar redireccion HTTP a HTTPS y cookies seguras.
- Confirmar procedencia y licencias de la musica.

Las pruebas anteriores corresponden al entorno local.
Los respaldos privados y las credenciales no forman parte
de los archivos de entrega.
