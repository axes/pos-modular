# Demo pública en Railway

Despliega interfaz y API juntas en un solo servicio (una URL). **Para operar en eventos se mantiene el PC
servidor local** (`docs/DESPLIEGUE.md`): es lo que permite vender sin internet. Railway es para que otras
personas (p. ej. el docente) prueben el MVP desde un enlace.

## Requisitos

- Cuenta en Railway con plan **Hobby** activo (el plan de prueba no permite desplegar una vez vencido).
- El repositorio `axes/pos-modular` en GitHub.

## Pasos

1. **New Project → Deploy from GitHub repo → `axes/pos-modular`.** Railway detecta `railway.json` y construye
   con el `Dockerfile` (compila la interfaz y arma el servidor).
2. **Agregar un volumen** al servicio: *Settings → Volumes → New Volume*, punto de montaje **`/data`**
   (1 GB es más que suficiente). Ahí quedan la base SQLite, las imágenes de productos y la clave de sesión.
3. **Variables** (*Variables*):

   | Variable | Valor |
   |---|---|
   | `POS_ADMIN_PASSWORD` | Una contraseña propia para el usuario `admin` (no usar la de demostración) |
   | `POS_SEED_ON_STARTUP` | `true` para cargar los datos de demostración la primera vez |
   | `POS_JWT_SECRET` | Opcional: si se omite se genera y se guarda en el volumen |

   No configurar `POS_BLUELINE_*` ni `POS_SOFTLAND_*` en la demo pública: así las boletas y los envíos a Softland
   quedan **simulados** y no se consumen folios reales.
4. **Settings → Networking → Generate Domain** para obtener la URL pública (`https://…up.railway.app`).
5. Verificar `https://…/health` (debe responder `"estado": "ok"` con la hora de Chile), la caja en `/` y la
   administración en `/admin`.

Cada push a `main` vuelve a desplegar automáticamente; los datos del volumen se conservan.

## Notas

- La semilla solo carga datos si la base está vacía; los cambios hechos en la demo se mantienen entre despliegues.
- Para reiniciar la demo desde cero: borrar `pos.db` del volumen (o recrear el volumen) y redesplegar.
- Los PIN de demostración (`cajero1`/`1234`, `cajero2`/`5678`) son públicos en el README; cámbielos desde
  `/admin → Usuarios` si la URL se comparte fuera del equipo.
- Vercel sigue publicando el prototipo de demostración (sin backend).
