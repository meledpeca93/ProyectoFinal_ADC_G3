# Esquema de Exposición y Defensa Grupal (Máximo 35 minutos)

- **Proyecto:** Buscaminas — Proyecto 3 · Arquitectura de Computadoras (UTH)
- **Responsable de documentación y coordinación de exposición:** Edith Palencia (`202230120024`)

## Distribución del tiempo (35 minutos máximo)

| Bloque | Duración | Responsables sugeridos | Contenido clave a presentar |
|---|---|---|---|
| **1. Presentación del proyecto y arquitectura** | **7 min** | Milton (01), Kenaliz (06), Edith (07) | Objetivo del proyecto, reglas del Buscaminas, niveles (`8×8`, `10×10`, `12×12`), fórmula de puntaje y diagrama de arquitectura (`Navegador → Caddy → Gunicorn/Django → PostgreSQL`). |
| **2. Demostración en vivo del juego** | **8 min** | Nelsi (02), Emerson (03), Ismael (04), Dimas (05) | Acceso desde teléfono/red externa con HTTPS, registro/login, jugar niveles, primer clic seguro, cascada BFS, modo bandera, victoria/derrota/tiempo agotado, audio, historial y clasificación Top 10. |
| **3. Demostración de administración e infraestructura** | **10 min** | Melvin (08) y Edith (07) | Ejecución de `docker compose ps`, inspección de redes (`frontend`/`backend`) y volúmenes (`pgdata`/`static`), `docker stats`, logs, fallo controlado + recuperación, persistencia tras `down/up` y respaldo/restauración con `pg_dump` / `pg_restore`. |
| **4. Defensa individual y preguntas** | **10 min** | **Los 8 integrantes** | Cada integrante explica su módulo/código y ejecuta una tarea o verificación en vivo ante el catedrático. |

## Checklist antes de iniciar la defensa
- [ ] URL pública con HTTPS activa y probada desde datos móviles.
- [ ] Usuario de prueba funcional (`README.md`).
- [ ] Terminal SSH lista en el servidor Linux para comandos Docker y PostgreSQL.
- [ ] Suite de pruebas `docker compose exec api python manage.py test` lista para ejecutar en vivo.
