# Buscaminas · Proyecto 3 — Arquitectura de Computadoras (UTH)

Aplicación web de Buscaminas de un solo jugador desarrollada con **Python 3.12**, **Django 5.2 LTS**, **PostgreSQL 16**, **Gunicorn**, **Caddy** y **Docker Compose**, desplegada sobre **Linux** con **HTTPS**.

- **Repositorio:** https://github.com/meledpeca93/ProyectoFinal_ADC_G3
- **URL pública:** https://buscaminas.proyectoclasemp.space
- **Usuario de prueba:** `usuario_prueba` / Contraseña: `PruebaUTH2026!` *(confirmar credenciales activas antes de la defensa)*

---

## Equipo de Desarrollo (Grupo 8)

| # | Integrante | Cuenta | Módulo / Responsabilidad |
|---|---|---|---|
| 01 | Milton Javier Mejía Bardales | `202410011134` | Experiencia visual global, Inicio y Resultado |
| 02 | Nelsi Johana García Cerín | `202310030084` | Cuentas, autenticación y perfil del jugador |
| 03 | Emerson Ariel Midence | `202010110222` | Motor del Buscaminas y API autoritativa |
| 04 | Ismael Edgardo Funez | `202010010108` | Tablero jugable e interacción escritorio/móvil |
| 05 | Dimas Hernández | `202410110004` | Historial, estadísticas y clasificación global |
| 06 | Kenaliz Ayeska Chávez Servellón | `202410010301` | Instrucciones, dificultades y experiencia de audio |
| 07 | Edith Palencia | `202230120024` | Calidad integral, evidencias y documentación técnica |
| 08 | Melvin Edgardo Peña Caballero | `201230010100` | Docker, PostgreSQL, despliegue y coordinación |

---

## Estructura del Repositorio

```text
ProyectoFinal_ADC_G3/
├── compose.yaml                  # Orquestación de servicios db, api y web
├── .env.example                  # Plantilla de variables de entorno (sin secretos)
├── .gitignore                    # Excluye .env, entornos virtuales y respaldos
├── README.md                     # Guía de instalación, despliegue y administración
├── CREDITOS.md                   # Procedencia y licencias de audio e imágenes
├── Implementacion_realizadas.md  # Bitácora técnica de integración por módulos
├── api/                          # Proyecto Django (Dockerfile, manage.py, apps)
│   ├── config/                   # settings.py, urls.py, wsgi.py
│   ├── cuentas/                  # Registro, login, logout y PerfilJugador
│   ├── juego/                    # Motor, modelos Partida/Movimiento, tablero y API
│   ├── estadisticas/             # Historial, estadísticas y clasificación Top 10
│   └── templates/                # Plantilla base y vistas globales
├── web/                          # Proxy inverso Caddy (Dockerfile y Caddyfile)
├── db/                           # Script de inicialización PostgreSQL (init.sql)
└── docs/                         # Documentación, matriz de pruebas y bitácora IA
```

---

## Ejecución en Entorno Local

1. **Clonar el repositorio y preparar variables de entorno:**
   ```bash
   git clone https://github.com/meledpeca93/ProyectoFinal_ADC_G3.git
   cd ProyectoFinal_ADC_G3
   cp .env.example .env
   ```
   Edita `.env` y define valores seguros para `POSTGRES_PASSWORD` y `DJANGO_SECRET_KEY` (por ejemplo con `openssl rand -hex 32`).

2. **Construir imágenes y levantar los servicios:**
   ```bash
   docker compose config --quiet
   docker compose up -d --build
   docker compose ps
   ```

3. **Verificar salud y ejecutar pruebas automatizadas:**
   ```bash
   curl -fsS http://127.0.0.1:8080/salud/
   docker compose exec api python manage.py test
   ```

4. **Acceder a la aplicación:**
   - Inicio: `http://127.0.0.1:8080/`
   - Estado del sistema: `http://127.0.0.1:8080/salud/`

---

## Comandos de Despliegue y Administración

### Inspección del sistema y contenedores
```bash
uname -m && lscpu && uname -r
free -h && df -h
docker compose ps
docker network ls
docker volume ls
docker stats --no-stream
```

### Validación de seguridad en Django y logs
```bash
docker compose exec api python manage.py check --deploy
docker compose logs -f api
docker compose logs -f web
```

### Actualización conservando datos
```bash
git pull
docker compose build api
docker compose up -d api
docker compose exec api python manage.py migrate
```

### Respaldo y recuperación de PostgreSQL
```bash
# Crear respaldo en formato personalizado
docker compose exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc > respaldo_$(date +%F_%H%M).dump

# Restaurar respaldo sobre la base existente
docker compose exec -T db pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists < respaldo_AAAA-MM-DD_HHMM.dump
```

### Detener servicios sin borrar volúmenes
```bash
docker compose down
```
