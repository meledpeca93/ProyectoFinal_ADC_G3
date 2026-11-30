# Matriz de Pruebas y Evidencias — Buscaminas (Grupo 8)

- **Proyecto:** Buscaminas — Proyecto 3 · Arquitectura de Computadoras (UTH)
- **Responsable 07:** Edith Palencia (`202230120024`) — Calidad integral, evidencias y documentación técnica
- **Rama asignada:** `feature/edith-calidad`
- **Repositorio:** https://github.com/meledpeca93/ProyectoFinal_ADC_G3
- **Stack tecnológico:** Python 3.12, Django 5.2 LTS, PostgreSQL 16, Gunicorn, Caddy y Docker Compose (`buscaminas_g3`)

---

## 1. Matriz de Pruebas Específicas del Juego (B1–B6)

| ID | Caso de prueba | Procedimiento | Resultado esperado | Responsable técnico | Resultado obtenido | Hallazgo / Corrección / Evidencia |
|---|---|---|---|---|---|---|
| **B1** | Primer clic seguro | Realizar el primer clic en cualquier casilla del tablero (esquina, borde o centro). | Nunca es mina; la casilla elegida y su zona 3×3 adyacente quedan libres de minas. | Emerson Midence (03) / Ismael Funez (04) | Aprobado en pruebas unitarias (1,000 tableros) | Verificado con `test_primer_clic_seguro_y_1000_tableros` |
| **B2** | Número exacto de minas | Generar tableros en Fácil (8×8), Normal (10×10) y Difícil (12×12) tras el primer clic. | El tablero contiene exactamente 10 minas en Fácil, 18 en Normal y 30 en Difícil. | Emerson Midence (03) | Aprobado en pruebas unitarias | Conteo verificado por nivel |
| **B3** | Expansión BFS en casilla 0 | Descubrir una casilla con 0 minas vecinas. | Expande en cascada las casillas vecinas válidas sin revelar minas ni sobrescribir banderas. | Emerson Midence (03) / Ismael Funez (04) | Aprobado en pruebas unitarias | Recorrido BFS validado |
| **B4** | Bandera en casilla descubierta | Intentar colocar o alternar una bandera sobre una casilla ya descubierta. | Acción rechazada por el servidor/interfaz sin alterar el estado del tablero. | Emerson Midence (03) / Ismael Funez (04) | *Completar tras validación final* | Adjuntar captura/respuesta |
| **B5** | Descubrir casilla con bandera | Intentar descubrir una casilla marcada con bandera. | Acción rechazada hasta que el usuario retire la bandera primero. | Emerson Midence (03) / Ismael Funez (04) | *Completar tras validación final* | Adjuntar captura/respuesta |
| **B6** | Victoria al descubrir seguras | Descubrir todas las casillas seguras del nivel (54 en Fácil, 82 en Normal, 114 en Difícil). | Estado cambia a `GANADA`, puntaje oficial calculado una sola vez en servidor y acciones posteriores bloqueadas (HTTP 409). | Emerson Midence (03) / Milton Mejía (01) | *Completar tras validación final* | Adjuntar captura de pantalla de victoria |

---

## 2. Matriz de Pruebas Comunes Obligatorias (C01–C17)

| ID | Prueba | Procedimiento | Resultado esperado | Responsable técnico | Resultado obtenido | Hallazgo / Corrección / Evidencia |
|---|---|---|---|---|---|---|
| **C01** | Registro | Registrar un usuario válido; intentar repetir `username`; probar contraseña débil. | Cuenta creada con `PerfilJugador` 1:1 en caso válido; errores claros en casos inválidos. | Nelsi García (02) | Parcialmente verificado | Captura `/cuentas/registro/` y 16 tests de `cuentas` pasando |
| **C02** | Autenticación y cierre | Iniciar sesión, cerrar sesión mediante `POST /cuentas/logout/` y solicitar ruta privada. | Cierra sesión por POST y redirige al inicio de sesión en rutas protegidas. | Nelsi García (02) | Verificado | Confirmado en logs de Docker (`POST /cuentas/logout/ 302`) |
| **C03** | Privacidad | Autenticarse como Usuario A e intentar acceder a la partida o resultado de Usuario B. | Respuesta HTTP `404` sin exponer datos ni estado privado de la partida ajena. | Emerson Midence (03) / Nelsi García (02) | Verificado | Cubierto por suite de pruebas Django |
| **C04** | Partida completa | Completar una partida de principio a fin en nivel Fácil. | Flujo completo funcional con persistencia en PostgreSQL y redirección al resultado. | Emerson Midence (03) / Ismael Funez (04) | Verificado en integración | Documentado en `Implementacion_realizadas.md` (43 tests) |
| **C05** | Tres niveles | Comparar dimensiones, minas, tiempo límite y multiplicador de Fácil, Normal y Difícil. | Coinciden con 8×8/10/240s/×1.0, 10×10/18/360s/×1.5 y 12×12/30/480s/×2.0. | Emerson Midence (03) / Kenaliz Chávez (06) | Verificado | Visible en tarjetas de niveles y backend |
| **C06** | Victoria y derrota | Forzar victoria, derrota (mina), abandono y bloqueo post-finalización. | Estados finales correctos; cualquier acción tras finalizar responde `409` y bloquea el tablero. | Emerson Midence (03) / Ismael Funez (04) / Milton Mejía (01) | Parcialmente verificado | Partidas `Perdida` y `Abandonada` registradas en `/historial/` |
| **C07** | Tiempo agotado | Dejar transcurrir el límite de tiempo en una partida activa. | Partida pasa a `TIEMPO_AGOTADO` con puntaje `0` y bloqueo de jugadas. | Emerson Midence (03) / Ismael Funez (04) | Verificado | Visible registro `Tiempo agotado` con puntaje `0` en `/historial/` |
| **C08** | Cálculo de puntaje | Comparar el puntaje de victoria devuelto con `(800 + 3 * segundos_restantes) * multiplicador`. | Coincide exactamente con el cálculo manual redondeado en el servidor. | Emerson Midence (03) | Verificado | Ejemplo observado: Fácil con 190 s restantes → `(800 + 3*190)*1.0 = 1370` |
| **C09** | Recarga | Recargar el navegador a mitad de una partida en curso. | Mantiene partida, tablero y segundos restantes reales; no reinicia el reloj ni crea otra partida. | Emerson Midence (03) / Ismael Funez (04) | Verificado en PR #3 | Confirmado en tablero interactivo |
| **C10** | Envío duplicado | Repetir la misma jugada con igual `numero` de secuencia o duplicar el cierre. | Idempotente: no se duplica movimiento, partida ni puntaje. | Emerson Midence (03) / Ismael Funez (04) | Verificado | Restricción única `(partida, numero)` en `Movimiento` |
| **C11** | Historial y clasificación | Jugar varias partidas en distintos niveles y consultar `/historial/` y `/clasificacion/`. | Historial paginado y filtrado por usuario; clasificación Top 10 separada por nivel con desempates. | Dimas Hernández (05) | Verificado | Capturas reales de `/historial/` y `/clasificacion/` |
| **C12** | Controles de audio | Ajustar volúmenes, silenciar, recargar y probar reproducción tras interacción del usuario. | Preferencias persisten en `PerfilJugador` y el audio inicia tras interacción sin errores. | Nelsi García (02) / Kenaliz Chávez (06) | Parcialmente verificado | Captura de sliders y switch en `/perfil/`; falta confirmar audio en partida |
| **C13** | Computadora y teléfono | Probar la interfaz en escritorio y en vista móvil (360 px de ancho) incluyendo modo bandera. | Sin scroll horizontal a 360 px; controles táctiles, pulsación larga (500 ms) y modo bandera operativos. | Ismael Funez (04) / Milton Mejía (01) / Kenaliz Chávez (06) | Parcialmente verificado | Captura móvil en `proyectoclasemp.space`; falta video de modo bandera |
| **C14** | Usuarios simultáneos | Dos usuarios juegan al mismo tiempo desde distintos dispositivos o sesiones. | Partidas, tiempos, movimientos y sesiones de cada usuario permanecen aislados y sin mezclarse. | Emerson Midence (03) / Nelsi García (02) | *Completar con captura simultánea* | Serialización por usuario implementada en PostgreSQL |
| **C15** | Persistencia | Ejecutar `docker compose down` (sin `-v`) y luego `docker compose up -d`. | Usuarios, perfiles, partidas, historial y archivos estáticos persisten tras recrear contenedores. | Melvin Peña (08) | Verificado | Documentado en entrega `v0.1.0` (`buscaminas_g3_pgdata`) |
| **C16** | Acceso público HTTPS | Abrir la URL pública desde otra red/datos móviles y probar petición `http://`. | Certificado válido, redirección automática de HTTP a HTTPS y acceso externo funcional. | Melvin Peña (08) | Verificado en móvil | Capturas de `proyectoclasemp.space` y `buscaminas.proyectoclasemp.space` |
| **C17** | Respaldo y recuperación | Generar respaldo con `pg_dump`, borrar un dato de prueba y restaurar con `pg_restore`. | El dato eliminado se recupera íntegramente y existe copia del respaldo fuera del servidor. | Melvin Peña (08) | *Pedir captura final a Melvin* | Adjuntar evidencia de `pg_dump` y `pg_restore` |

---

## 3. Evidencias Complementarias Obligatorias

- [x] Suite automatizada ejecutada en contenedor (`python manage.py test` — 43 pruebas pasando + pruebas de calidad).
- [ ] Captura de red (DevTools Network) demostrando que no se envían posiciones de minas durante una partida `EN_CURSO`.
- [ ] Video corto jugando en teléfono móvil usando el botón **Modo bandera**.
- [ ] Evidencias de hardware/kernel y carga (`uname -m`, `lscpu`, `free -h`, `df -h`, `uname -r`, `docker stats --no-stream`, pruebas `ab` con `-c 10` y `-c 20`, fallo controlado).

---

## 4. Firmas de Validación del Equipo

| # | Integrante | Cuenta | Módulo | Firma |
|---|---|---|---|---|
| 01 | Milton Javier Mejía Bardales | `202410011134` | UI global, Inicio y Resultado | ______________________ |
| 02 | Nelsi Johana García Cerín | `202310030084` | Cuentas, autenticación y perfil | ______________________ |
| 03 | Emerson Ariel Midence | `202010110222` | Motor del Buscaminas y API | ______________________ |
| 04 | Ismael Edgardo Funez | `202010010108` | Tablero jugable escritorio/móvil | ______________________ |
| 05 | Dimas Hernández | `202410110004` | Historial, estadísticas y ranking | ______________________ |
| 06 | Kenaliz Ayeska Chávez Servellón | `202410010301` | Instrucciones, dificultades y audio | ______________________ |
| 07 | Edith Palencia | `202230120024` | Calidad integral y documentación | ______________________ |
| 08 | Melvin Edgardo Peña Caballero | `201230010100` | Docker, PostgreSQL y despliegue | ______________________ |
