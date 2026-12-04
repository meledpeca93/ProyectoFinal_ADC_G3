#!/usr/bin/env bash
# Recolecta las evidencias de infraestructura (tabla 7.1 del enunciado).
# Ejecutar en el servidor, desde la raíz del repositorio:  bash docs/evidencias/recolectar_infra.sh
# Solo lee información; no modifica contenedores ni volúmenes.
set -u
SALIDA="docs/evidencias/infra_$(date +%F_%H%M).txt"
mkdir -p docs/evidencias

seccion() { printf '\n===== %s =====\n$ %s\n' "$1" "$2" >> "$SALIDA"; bash -c "$2" >> "$SALIDA" 2>&1; }

{ echo "Evidencias de infraestructura · $(date -Is) · $(hostname)"; } > "$SALIDA"

seccion "Arquitectura de CPU"           "uname -m"
seccion "Detalle de CPU"                "lscpu"
seccion "Kernel (compartido con los contenedores)" "uname -r"
seccion "Memoria"                       "free -h"
seccion "Disco"                         "df -h"
seccion "Contenedores del proyecto"     "docker compose ps"
seccion "Imágenes"                      "docker image ls"
seccion "Redes del proyecto"            "docker network ls --filter name=buscaminas_g3"
seccion "Detalle red backend (debe ser internal=true)" "docker network inspect buscaminas_g3_backend --format '{{.Name}} internal={{.Internal}}'"
seccion "Volúmenes del proyecto"        "docker volume ls --filter name=buscaminas_g3"
seccion "Consumo en reposo"             "docker stats --no-stream"
seccion "Puertos publicados (solo web debe estar expuesto)" "docker compose ps --format 'table {{.Service}}\t{{.Ports}}'"
seccion "Procesos de un contenedor vs host" "docker compose top api"
seccion "Chequeo de seguridad de Django" "docker compose exec -T api python manage.py check --deploy"
seccion "Salud"                         "curl -fsS http://127.0.0.1:\${WEB_PORT:-8080}/salud/"

echo "Evidencia guardada en $SALIDA"
