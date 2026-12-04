# Plan y matriz de pruebas · Buscaminas

Responsable de calidad: **Edith Palencia** (07). Cada prueba la firma el dueño del módulo (columna *Resp.*) cuando adjunta su evidencia en `docs/evidencias/`.

**Estados**

- ✅ Verificada: hay captura o salida de comando en `docs/evidencias/`.
- 🟡 Reportada: la bitácora de integración (`Implementacion_realizadas.md`) dice que se probó, pero falta repetirla y guardar la evidencia.
- ⬜ Pendiente: no hay registro de que se haya ejecutado.

> Regla: no se marca ✅ sin archivo de evidencia. La columna *Obtenido* se llena con lo que pasó de verdad, aunque haya fallado; si falló, se anota la corrección.

## 1. Pruebas específicas del juego (B1-B6)

| ID | Procedimiento | Esperado | Obtenido | Corrección | Evidencia | Resp. | Estado |
|---|---|---|---|---|---|---|---|
| B1 | Generar 1000 tableros (todos los niveles) con primer clic aleatorio y verificar que la casilla y sus 8 vecinas no son mina | Nunca es mina; zona 3×3 libre | | | `B1_primer_clic_1000.txt` | Emerson | ⬜ |
| B2 | Contar minas de cada tablero generado | Exactamente 10, 18 o 30 | | | `B2_conteo_minas.txt` | Emerson | ⬜ |
| B3 | Descubrir una casilla 0 | Cascada BFS correcta, sin descubrir minas | | | `B3_cascada.txt` | Emerson | ⬜ |
| B4 | Poner bandera sobre casilla descubierta | Rechazada | | | `B4_bandera_invalida.txt` | Emerson | ⬜ |
| B5 | Descubrir casilla con bandera | Rechazada hasta quitar la bandera | | | `B5_clic_bloqueado.txt` | Emerson | ⬜ |
| B6 | Descubrir la última casilla segura | Partida GANADA | | | `B6_victoria.txt` | Emerson | ⬜ |

Evidencias específicas del juego que pide el enunciado: prueba automatizada de 1000 primeros clics (B1), **captura de red del navegador sin posiciones de minas** y **vídeo en teléfono usando el modo bandera**.

## 2. Pruebas comunes (C01-C17)

| ID | Prueba / procedimiento | Esperado | Obtenido | Corrección | Evidencia | Resp. | Estado |
|---|---|---|---|---|---|---|---|
| C01 | Registrar usuario válido; repetir usuario; contraseña débil | Cuenta creada; errores claros en los inválidos | | | `C01_registro.png` | Nelsi | 🟡 |
| C02 | Iniciar sesión, cerrar sesión (POST) y abrir la ruta de jugar | Redirige a inicio de sesión al cerrar | | | `C02_login_logout.png` | Nelsi | 🟡 |
| C03 | Con el usuario B abrir `/partidas/<uuid>/resultado/` y la API de estado de una partida del usuario A | 404 en ambos | | | `C03_privacidad.png` | Emerson | 🟡 (solo resultado) |
| C04 | Jugar una partida completa en Fácil hasta ganar | Resultado y puntaje correctos | | | `C04_partida_facil.png` | Ismael | ⬜ (solo hay abandono probado) |
| C05 | Comparar tablero, tiempo y minas de los tres niveles | 8×8/10/240 s, 10×10/18/360 s, 12×12/30/480 s | | | `C05_niveles.png` | Kenaliz | 🟡 |
| C06 | Forzar victoria y derrota; intentar jugar después | Estado final correcto; acciones devuelven 409 | | | `C06_victoria_derrota.png` | Emerson | ⬜ |
| C07 | Dejar correr el tiempo (o reducirlo en un test) | `TIEMPO_AGOTADO`, puntaje 0 | | | `C07_tiempo.png` | Emerson | ⬜ |
| C08 | Comparar puntaje con (800 + 3 × segundos restantes) × multiplicador (1.0 / 1.5 / 2.0) | Iguales | | | `C08_puntaje.txt` | Emerson | ⬜ |
| C09 | Recargar a mitad de partida | Mismo tablero y tiempo restante; no se crea otra partida | | | `C09_recarga.png` | Ismael | 🟡 |
| C10 | Reenviar la misma jugada (mismo `numero`) desde la consola del navegador y con `curl` | Misma respuesta; no se duplica jugada ni puntaje | | | `C10_duplicado.txt` | Emerson | ⬜ |
| C11 | Jugar varias partidas en distintos niveles y revisar historial y Top 10 | Listados correctos y separados por nivel; solo victorias en clasificación | | | `C11_historial_clasificacion.png` | Dimas | ⬜ |
| C12 | Silenciar, mover volúmenes, recargar; comprobar que no suena nada antes de la primera interacción | Preferencias conservadas; audio solo tras interacción | | | `C12_audio.png` | Kenaliz | ⬜ |
| C13 | Jugar en escritorio y en teléfono real; ancho 360 px sin scroll horizontal | Interfaz usable, modo bandera táctil | | | `C13_movil.mp4` | Ismael / Milton | 🟡 (360 px medido, falta vídeo) |
| C14 | Dos usuarios juegan a la vez en dispositivos distintos; además dos pestañas del mismo usuario | Partidas no se mezclan; una sola partida activa por usuario | | | `C14_concurrencia.txt` | Emerson | ⬜ ⚠️ riesgo abierto |
| C15 | `docker compose down` y `up -d`; comprobar usuarios y partidas | Datos intactos | | | `C15_persistencia.txt` | Melvin | 🟡 |
| C16 | Abrir la URL pública desde otra red; probar `http://` | Candado válido; HTTP redirige a HTTPS | | | `C16_https.png` | Melvin | ⬜ |
| C17 | `pg_dump` → borrar una partida de prueba → `pg_restore` | El dato borrado vuelve | | | `C17_respaldo.txt` | Melvin | ⬜ |

## 3. Pruebas automatizadas (mínimo 10, `python manage.py test`)

El enunciado (8.1) exige que cubran como mínimo: lógica central del juego, cálculo de puntaje, finalización por tiempo, rechazo de acciones tras el final, idempotencia de jugadas duplicadas y privacidad entre usuarios. La bitácora reporta 43 pruebas pasando, pero hay que **confirmar con Emerson cuáles cubren cada punto**. Completa esta tabla leyendo `juego/tests*.py`:

Las pruebas de `juego/tests.py` (Emerson) cubren lo básico, y `juego/tests_calidad.py` (Edith) refuerza lo que faltaba o era débil. Revisado contra `main` (commit 5615712).

| Cobertura exigida | Prueba en `tests.py` | Prueba en `tests_calidad.py` |
|---|---|---|
| Primer clic seguro 3×3 sobre 1000 tableros (B1) | `MinasTests.test_primer_click_seguro` (solo un clic fijo, nivel Fácil) | `test_b1_primer_clic_seguro_en_1000_tableros_por_nivel` (3 niveles, esquinas y clics aleatorios) |
| Conteo exacto de minas por nivel (B2) | `test_cantidad_exacta_minas` (solo Fácil) | `test_b2_tablero_generado_tiene_minas_exactas_y_numeros_coherentes` |
| Cascada BFS (B3) | `test_bfs_expansion` (solo comprueba más de una casilla) | `test_b3_cascada_se_detiene_en_los_numeros`, `..._abierto_...`, `..._respeta_casillas_con_bandera`, `..._un_numero_solo_revela_esa_casilla` |
| Bandera inválida y clic en casilla con bandera (B4, B5) | solo funciones sueltas | `test_b4_bandera_sobre_casilla_descubierta_es_rechazada`, `test_b5_no_se_descubre_con_bandera_hasta_quitarla` |
| Victoria al descubrir la última segura (B6) | solo `verificar_victoria` | `test_b6_ultima_casilla_segura_gana_y_persiste_el_puntaje` |
| Cálculo de puntaje por nivel (C08) | `test_calculo_puntaje` (un valor) | `test_c08_puntaje_coincide_con_el_calculo_manual` (7 valores) |
| Finalización por tiempo agotado (C07) | solo la función `tiempo_agotado` | `test_c07_tiempo_agotado_en_consulta_de_estado`, `test_c07_jugada_tardia_responde_409_y_no_se_registra` |
| Acción tras el final devuelve 409 (C06) | `test_movimiento_partida_finalizada` (tras abandonar) | `test_c06_derrota_...`, `test_accion_tras_la_victoria_responde_409_y_no_cambia_el_puntaje` |
| Jugada duplicada idempotente (C10) | `test_movimiento_repetido` (solo descubrir) | `test_c10_bandera_repetida_es_idempotente`, `test_c10_mismo_numero_con_otra_jugada_responde_409`, `test_secuencia_saltada_responde_409` |
| Privacidad: partida ajena devuelve 404 (C03) | `test_partida_ajena` (solo estado) | `test_c03_partida_ajena_responde_404_en_todas_las_rutas`, `test_visitante_sin_sesion_es_enviado_al_acceso` |
| Una sola partida activa por usuario y usuarios simultáneos (C14) | `test_tablero_reanuda_la_partida_y_reemplaza_solo_al_confirmar` | `test_c14_dos_usuarios_no_mezclan_sus_partidas`, `test_c14_una_sola_partida_activa_por_usuario` (no prueban concurrencia real con dos pestañas a la vez) |
| Recarga sin reiniciar el reloj (C09) | `test_tablero_reanuda_...` | `test_c09_recargar_no_reinicia_el_reloj_ni_crea_otra_partida` |
| El servidor no filtra minas ni acepta puntaje del cliente | no hay | `test_respuesta_publica_no_filtra_minas_...`, `test_el_servidor_ignora_minas_y_puntaje_enviados_por_el_cliente` |
| CSRF y cierre de sesión por POST | no hay | `test_los_post_exigen_token_csrf`, `test_cierre_de_sesion_solo_por_post` |
| Catálogo de niveles (C05) | no hay | `test_c05_catalogo_de_niveles_coincide_con_el_enunciado`, `test_c05_los_dos_catalogos_de_niveles_coinciden` |
| Registro, login, logout (C01, C02) | `cuentas/tests.py` (Nelsi) | sin cambios |

**Hallazgo de la suite.** `test_hallazgo_puntaje_guardado_y_puntaje_oficial_difieren_con_decimales` está marcada como fallo esperado. `finalizar_partida` guarda el puntaje con `int()` (trunca) y `calcular_puntaje_oficial` usa `round()`. Con multiplicador 1.5 y 103 segundos restantes dan 1663 y 1664. Lo que se guarda y se muestra en el resultado real es el valor truncado. Falta decidir una sola regla de redondeo.

Ejecución para la evidencia:

```bash
docker compose exec api python manage.py test -v 2 2>&1 | tee docs/evidencias/tests_$(date +%F).txt
```

## 4. Hallazgos de calidad detectados al revisar la documentación del equipo

| # | Hallazgo | Por qué importa | Acción sugerida | Dueño |
|---|---|---|---|---|
| H1 | `.env.example` trae valores reales (`POSTGRES_PASSWORD=Grupo3ADC_2026`, `DJANGO_SECRET_KEY=Grupo3_ADC_2026`) y dominios | Las reglas del equipo y del enunciado piden secretos fuera de Git y `.env.example` sin secretos | Reemplazar por `cambia_esto` y cambiar las claves reales en el servidor | Melvin |
| H2 | `.gitignore` solo excluye `.env`, `.venv/`, `__pycache__/`, `*.py[cod]`, `staticfiles/` | El enunciado pide que excluya también los respaldos | Añadir `*.dump`, `*.sql.gz` y `respaldos/` | Melvin |
| H3 | Concurrencia de "una partida activa por usuario" con varias pestañas quedó marcada como pendiente | Es el caso C14 y un criterio de la rúbrica | Prueba con dos pestañas; el último PR dice que se serializa con bloqueo de fila, falta evidencia | Emerson |
| H4 | `CREDITOS.md` dice "Autoría y licencia pendientes de confirmar" en las dos pistas de música | El enunciado exige recursos propios o con licencia que permita su uso | Confirmar autor y licencia o reemplazar por pistas CC0 | Kenaliz / Melvin |
| H5 | `compose.yaml` publica `127.0.0.1:15432→5432` para DBeaver | Solo es loopback, pero el criterio de despliegue dice "PostgreSQL sin puertos públicos" | Quitar ese puerto y la red `dbeaver_local` en el servidor de producción, o documentarlo como solo local | Melvin |
| H6 | El README usa "Grupo 8" y el repositorio/AGENTS.md "Grupo 3" | Inconsistencia visible en el informe y la presentación | Que el equipo decida un solo nombre | Todos |
| H7 | Los comandos de respaldo del README usaban `$POSTGRES_USER` del shell del host | Si `.env` no está exportado, `pg_dump` falla | Expandir las variables dentro del contenedor (ya corregido en el README revisado) | Edith |

## 5. Firmas de aprobación

| Responsable | Módulo | Firma | Fecha |
|---|---|---|---|
| Milton Javier Mejía Bardales | Visual, Inicio, Resultado | | |
| Nelsi Johana García Cerín | Cuentas y perfil | | |
| Emerson Ariel Midence | Motor y API | | |
| Ismael Edgardo Funez | Tablero | | |
| Dimas Hernández | Historial y clasificación | | |
| Kenaliz Ayeska Chávez Servellón | Instrucciones y audio | | |
| Edith Palencia | Calidad y documentación | | |
| Melvin Edgardo Peña Caballero | Docker y despliegue | | |
