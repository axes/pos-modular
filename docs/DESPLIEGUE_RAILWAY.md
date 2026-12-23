# Demo pública en Railway

Despliega interfaz y API juntas en un solo servicio (una URL). **Para operar en eventos se mantiene el PC
servidor local** (`docs/DESPLIEGUE.md`): es lo que permite vender sin internet. Railway es para que otras
personas (p. ej. el docente) prueben el MVP desde un enlace.

## Requisitos

- Cuenta en Railway con plan **Hobby** activo (el plan de prueba no permite desplegar una vez vencido).
- El repositorio `axes/pos-modular` en GitHub.

## Pasos

1. **New Project → Deploy from GitHub repo → `axes/pos-modular`.** Railway detecta `railway.json` y construye
   con el `Dockerfile` (compila la interfaz y arma el servidor). En *Settings → Source → Branch* elegir **`staging`**.
   **Antes de que el servicio arranque con datos**, completar los pasos 2 y 3: si el primer despliegue corre sin
   volumen ni variables, la semilla se carga con valores por defecto y luego se vuelve a cargar en el volumen vacío
   con otros (por ejemplo, otra contraseña de `admin`).
2. **Agregar un volumen** al servicio: *Settings → Volumes → New Volume*, punto de montaje **`/data`**
   (1 GB es más que suficiente). Ahí quedan la base SQLite, las imágenes de productos y la clave de sesión.
3. **Variables** (*Variables*):

   | Variable | Valor |
   |---|---|
   | `POS_ADMIN_PASSWORD` | Una contraseña propia para el usuario `admin` (no usar la de demostración) |
   | `POS_SEED_ON_STARTUP` | `true` para cargar los datos de demostración la primera vez |
   | `POS_JWT_SECRET` | Opcional: si se omite se genera y se guarda en el volumen |

   No configurar `POS_BLUELINE_*`, `POS_SOFTLAND_*` ni `POS_SMTP_*` en la demo pública: así las boletas y los envíos a Softland
   quedan **simulados** y no se consumen folios reales.
4. **Settings → Networking → Generate Domain** para obtener la URL pública (`https://…up.railway.app`).
5. Verificar `https://…/health` (debe responder `"estado": "ok"` con la hora de Chile), la caja en `/` y la
   administración en `/admin`.

## Ambiente staging (actual)

| | |
|---|---|
| URL | https://pos-modular-production-5090d4e0.up.railway.app |
| Rama desplegada | `staging` (Railway redespliega solo en cada push a esa rama). **Verificar** en *Settings → Source → Branch*: el 15-12-2026 el servicio desplegó commits de `main` |
| Volumen | `/data` — verificado: los datos se conservan entre despliegues |
| Integraciones | simuladas (sin `POS_BLUELINE_*`, `POS_SOFTLAND_*` ni `POS_SMTP_*`) |
| Contraseña de `admin` | la de `POS_ADMIN_PASSWORD` en Railway (no `admin1234`); la guarda quien administra el proyecto, fuera del repositorio |

### Publicar en staging

1. El cambio entra a `main` por pull request (revisado y aprobado por una persona).
2. Solo cuando la persona lo pide: `git switch main && git pull && git push origin main:staging`.
3. Esperar el despliegue (2–3 min, *Deployments* en Railway) y verificar:
   - `GET /health` responde `"estado": "ok"` con la hora de Chile;
   - la caja en `/` y la administración en `/admin` cargan;
   - el cambio publicado funciona (idealmente con una caja libre y luego cancelando la venta y cerrando la caja de prueba).

`main` puede avanzar sin publicar: staging solo cambia con el push explícito a la rama `staging`.

## Notas

- La semilla solo carga datos si la base está vacía; los cambios hechos en la demo se mantienen entre despliegues.
- Para reiniciar la demo desde cero: borrar `pos.db` del volumen (o recrear el volumen) y redesplegar.
- `POS_ADMIN_PASSWORD` solo se aplica cuando la base está vacía. Con datos cargados, la contraseña se cambia desde
  `/admin → Usuarios`; cambiar la variable no tiene efecto.
- Tras 5 intentos fallidos de inicio de sesión (admin, cajero o PIN de autorización) ese usuario queda bloqueado
  5 minutos. El bloqueo vive en memoria: se libera solo o al redesplegar. No probar credenciales en bucle.
- Para autorizar descuentos en la caja, el administrador debe definir antes su PIN de autorización en `/admin`
  (vence a las 24 h).
- Los PIN de demostración (`cajero1`/`1234`, `cajero2`/`5678`) son públicos en el README; cámbielos desde
  `/admin → Usuarios` si la URL se comparte fuera del equipo.
- Vercel sigue publicando el prototipo de demostración (sin backend).
- Migraciones: al iniciar se aplican solas. La base del volumen, creada antes de Alembic, se reconoce y se actualiza sin
  perder datos (D-031). Antes de publicar un cambio con migraciones conviene descargar un respaldo del volumen.
