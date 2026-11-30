# Bitácora de Uso Responsable de Inteligencia Artificial

- **Proyecto:** Buscaminas — Proyecto 3 · Arquitectura de Computadoras (UTH)
- **Grupo:** Grupo 8 (8 integrantes)
- **Repositorio:** https://github.com/meledpeca93/ProyectoFinal_ADC_G3
- **Responsable de Calidad y Documentación:** Edith Palencia (`202230120024`)

## Registro de consultas relevantes

| Fecha | Consulta realizada | Recomendación recibida | Decisión (incorporar, modificar o descartar) | Verificación realizada |
|---|---|---|---|---|
| 2026-11-22 | Estructura base de proyecto Django 5.2, configuración de Docker Compose (`db`, `api`, `web` con Caddy) y endpoint `/salud/`. | Separar redes `frontend` y `backend` (interna), usar volúmenes `pgdata` y `static`, ejecutar Gunicorn como usuario no root y validar conexión SQL en `/salud/`. | Incorporada con cambios (se añadió puerto local `127.0.0.1:15432` para inspección con DBeaver y negociación de formato HTML/JSON en `/salud/`). | `docker compose config --quiet`, arranque de los 3 contenedores saludables y respuesta HTTP 200 en `/salud/`. |
| 2026-11-23 | Flujo de autenticación, creación de `PerfilJugador` 1:1 con `User` y cierre de sesión seguro por `POST`. | Crear perfil en transacción al registrar usuario, proteger rutas con `@login_required` / `LoginRequiredMixin` y exigir token CSRF en `POST /cuentas/logout/`. | Incorporada. | Ejecución de pruebas automatizadas en la app `cuentas` (`python manage.py test cuentas`) y prueba manual en navegador. |
| 2026-11-24 | Diseño de interfaz Dark Neon responsive (360 px a escritorio) y reproducción de música de fondo respetando bloqueo de autoplay. | Usar variables CSS (`--bg`, `--panel`, `--cyan`), escalado adaptativo en móvil y reintento de audio tras la primera interacción del usuario. | Incorporada con ajustes visuales propios de cada vista. | Revisión en Chrome DevTools en resoluciones desde 360×640 hasta 1648×928 sin desplazamiento horizontal. |
| 2026-11-26 | Generación de minas tras el primer clic con zona segura 3×3, expansión en cascada BFS e idempotencia de jugadas. | Excluir la casilla inicial y sus 8 vecinas al muestrear minas, validar movimientos en servidor y usar restricción única `(partida, numero)` en `Movimiento`. | Incorporada. | Ejecución de suite de pruebas Django (`python manage.py test`) validando conteo de minas, BFS y rechazo post-finalización (HTTP 409). |
| 2026-11-28 | Consultas optimizadas para historial paginado y clasificación Top 10 por dificultad con desempate. | Filtrar únicamente partidas finalizadas, usar `Paginator` en `/historial/` y ordenar ranking por puntaje descendente, menor duración y fecha. | Incorporada. | Verificación visual en `/historial/` y `/clasificacion/` con partidas reales almacenadas en PostgreSQL. |
| 2026-11-30 | Estructuración de la matriz de pruebas `B1–B6` y `C01–C17`, pruebas automatizadas de calidad y redacción de documentación técnica. | Mapear cada caso de la guía oficial a evidencias verificables, incluir prueba de 1,000 tableros seguros y documentar despliegue y administración. | Incorporada y adaptada a los archivos reales del repositorio. | Revisión cruzada contra la rúbrica de evaluación (Sección 13) y estructura del repositorio. |
