# Bitácora de uso de IA

Formato del enunciado (sección 9): cada entrada indica qué se consultó, qué se recomendó, qué se decidió y cómo se verificó. Esta bitácora es un anexo del informe técnico. Cada integrante añade sus consultas relevantes; **no se inventan entradas**.

| Fecha | Quién | Herramienta | Consulta realizada | Recomendación recibida | Decisión (incorporar, modificar o descartar) | Verificación realizada |
|---|---|---|---|---|---|---|
| (fecha de la sesión de Melvin) | Melvin | Codex | Esqueleto Django, configuración de Compose y proxy, pruebas de salud y documentación de la v0.1.0 | Estructura `api/`, `web/`, `db/`, healthchecks encadenados y vista `/salud/` | Incorporada con cambios | `docker compose config --quiet`, `/salud/` por Caddy y 3 pruebas Django en un Compose aislado |
| 2026-12-02 | Edith | Claude | Qué debe entregar el paquete 07 y cómo organizar pruebas, evidencias, README e informe a partir del enunciado y del informe de distribución | Matriz C01-C17/B1-B6 con estados y responsables, scripts de evidencias, lista de hallazgos | Incorporada con cambios (se ajustaron estados y responsables al avance real del equipo) | Contraste de cada criterio con el enunciado y con `Implementacion_realizadas.md` |
| | | | | | | |
| | | | | | | |

## Cómo llenarla

1. Anota la consulta cuando la respuesta de la IA terminó en código, configuración o texto que usaste.
2. En *Decisión* indica si la incorporaste tal cual, con cambios o la descartaste.
3. En *Verificación* escribe qué hiciste para comprobarla (prueba, comando, captura, lectura de documentación). Una entrada sin verificación no sirve para la defensa.
4. Recuerda que cada integrante debe poder explicar y modificar en vivo el código que tiene en su módulo.
