#!/usr/bin/env bash
# Prueba de carga moderada y reproducible (sección 7.2 del enunciado).
# SOLO contra el servidor del propio grupo. Requiere ApacheBench:  sudo apt install apache2-utils
# Uso:  bash docs/evidencias/carga.sh https://buscaminas.proyectoclasemp.space/clasificacion/?nivel=facil
set -eu
URL="${1:?Indica la URL de tu propio servidor}"
SALIDA="docs/evidencias/carga_$(date +%F_%H%M).txt"
command -v ab >/dev/null || { echo "Falta 'ab' (apache2-utils)"; exit 1; }

{
  echo "Prueba de carga · $(date -Is) · $URL"
  echo "--- Consumo en reposo ---"; docker stats --no-stream
  for CONC in 10 10 10 20 20 20; do
    echo; echo "=== ab -n 300 -c $CONC ==="
    ab -n 300 -c "$CONC" "$URL" 2>&1 | grep -E "Concurrency Level|Complete requests|Failed requests|Requests per second|Time per request|Percentage|50%|95%|99%|Non-2xx"
    echo "--- docker stats justo después ---"; docker stats --no-stream
    sleep 5
  done
} | tee "$SALIDA"
echo "Guardado en $SALIDA. Anota solicitudes, latencia, fallos, CPU y memoria en el informe."
