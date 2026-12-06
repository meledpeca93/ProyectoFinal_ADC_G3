# Contratos API - Buscaminas Grupo 3

Documentacion actualizada de las rutas y estructuras implementadas.

## 1. Rutas de navegacion

| Metodo | Ruta | Funcion |
|---|---|---|
| GET | / | Inicio |
| GET | /instrucciones/ | Instrucciones |
| GET, POST | /cuentas/registro/ | Registro |
| GET, POST | /cuentas/login/ | Inicio de sesion |
| POST | /cuentas/logout/ | Cierre de sesion |
| GET, POST | /perfil/ | Perfil |
| GET | /inicio-juego/jugar/ | Tablero |
| GET | /partidas/<uuid>/resultado/ | Resultado |
| GET | /historial/ | Historial privado |
| GET | /clasificacion/ | Clasificacion publica |
| GET | /creditos/ | Creditos |
| GET | /salud/ | Estado del servicio |
| GET | /inicio-juego/resultado-demo/ | Demostracion |

## 2. Endpoints del juego

| Metodo | Ruta | Funcion |
|---|---|---|
| POST | /inicio-juego/partidas/nueva/ | Crear o recuperar partida |
| GET | /inicio-juego/api/partidas/activa/ | Recuperar partida activa |
| GET | /inicio-juego/api/partidas/<uuid>/estado/ | Consultar estado |
| POST | /inicio-juego/api/partidas/<uuid>/accion/ | Procesar movimiento |
| POST | /inicio-juego/api/partidas/<uuid>/abandonar/ | Abandonar partida |

Los endpoints privados requieren autenticacion.
Las operaciones POST requieren proteccion CSRF.

## 3. Creacion de partida

Ejemplo de solicitud JSON:

```json
{
  "nivel": "FACIL",
  "reemplazar": false
}
```

Niveles admitidos: FACIL, NORMAL y DIFICIL.

Una solicitud normal recupera la partida activa existente cuando corresponde.

Para reemplazar una partida se requiere confirmacion del usuario y el identificador vigente.

```json
{
  "nivel": "NORMAL",
  "reemplazar": true,
  "partida_actual_id": "<uuid>"
}
```

Un identificador obsoleto no autoriza reemplazar otra partida.

## 4. Movimientos

Ejemplo:

```json
{
  "numero": 1,
  "tipo": "DESCUBRIR",
  "f": 0,
  "c": 0
}
```

Tipos admitidos:

- DESCUBRIR
- BANDERA

Las coordenadas comienzan en cero.
El numero de movimiento sigue una secuencia por partida.
Los movimientos repetidos no deben aplicarse dos veces.
El servidor valida propiedad, coordenadas, estado y tiempo disponible.

## 5. Estado publico

Campos devueltos por estado_publico:

- ok
- partida_id
- estado
- dificultad
- tablero
- banderas
- descubiertas
- movimientos
- segundos_restantes
- puntaje
- resultado_url

El tablero es una matriz bidimensional.

Representacion de casillas:

- null: casilla oculta.
- B: bandera.
- 0 a 8: casilla descubierta.
- -1: mina revelada.

Las respuestas de creacion y recuperacion activa incluyen tambien nivel, filas, columnas, minas y tiempo.

## 6. Recuperacion

El endpoint de partida activa consulta la partida vigente del usuario autenticado.

Cuando no existe una partida activa devuelve:

```json
{
  "partida_activa": false
}
```

La recuperacion no depende exclusivamente del almacenamiento local del navegador.
El servidor conserva el estado y el tiempo oficial.
Las respuestas del endpoint de recuperacion incluyen Cache-Control: no-store.

## 7. Estados

- EN_CURSO
- GANADA
- PERDIDA
- TIEMPO_AGOTADO
- ABANDONADA

El servidor determina las transiciones, la duracion y el puntaje.

Las partidas finalizadas no aceptan nuevos movimientos.
Las partidas ajenas no pueden consultarse ni modificarse.

## 8. Seguridad y concurrencia

- Transacciones atomicas.
- Bloqueo de filas en operaciones criticas.
- Validacion de identificadores de partida.
- Control de movimientos repetidos.
- Validacion del tiempo antes de persistir acciones.
- Estado privado del tablero almacenado en PostgreSQL.
- Sincronizacion del cliente con el estado oficial del servidor.

## 9. Responsabilidades

Se conservan las responsabilidades establecidas en
DISTRIBUCION_EQUIPO.md y las aportaciones registradas
en Implementacion_realizadas.md.

Principio fundamental: el navegador propone y Django decide.
