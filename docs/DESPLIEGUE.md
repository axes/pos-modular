# Despliegue de POS Modular en red local

Frontend y backend viven en el mismo repositorio, pero se usan de dos formas distintas:

| Uso | Qué se publica | Dónde |
|---|---|---|
| **Demostración** | Solo el frontend, con datos ficticios | Vercel (https://pos-modular-ten.vercel.app) |
| **Operación (MVP)** | Backend + frontend servidos por el mismo programa | Un PC servidor en la red local del evento o tienda |

## Cómo funciona en la red local

Un solo PC ejecuta el **servidor POS** (FastAPI + base de datos). Ese mismo servidor publica la interfaz.
Los demás terminales **no instalan nada**: abren el navegador en `http://IP-DEL-SERVIDOR:8000`.
Todos leen y escriben en la misma base de datos, por lo que quedan sincronizados.

```
            Red local (Wi-Fi o cable)
 ┌──────────────────────────┐
 │ PC 1 · Servidor + Caja 1 │ ← http://localhost:8000
 │ FastAPI + SQLite + UI    │
 └────────────┬─────────────┘
      ┌───────┴────────┬─────────────────┐
 ┌────┴─────┐    ┌─────┴────┐      ┌─────┴────┐
 │ Caja 2   │    │ Caja 3   │      │ Tótem 1  │  ← http://192.168.1.10:8000
 │ navegador│    │ navegador│      │ navegador│
 └──────────┘    └──────────┘      └──────────┘
```

### Topología A — el servidor también es la Caja 1 (mínima)
1. En el PC 1, instalar y arrancar el servidor (ver abajo). Ese PC usa `http://localhost:8000` y actúa como Caja 1.
2. En la Caja 2, Caja 3, etc., abrir `http://IP-DEL-PC1:8000` en el navegador.

### Topología B — servidor dedicado (con más infraestructura)
Igual que la A, pero el PC servidor no se usa para vender: todas las cajas y tótems se conectan por IP.
No cambia nada en el código; solo cuál PC se usa como terminal.

Los terminales se crean en administración dentro de cada **sucursal** (evento o tienda): `Caja 1`, `Caja 2`,
`Tótem 1`. En cada PC se elige una vez qué terminal es; luego el cajero inicia sesión con su usuario y PIN y
abre su turno. Un terminal no puede tener dos turnos abiertos y un cajero no puede estar en dos terminales.

## Instalar y arrancar el servidor

Requisitos: Python 3.10 o superior y Node.js 18 o superior (solo para compilar la interfaz).

Instalación guiada (recomendada):

```bash
git clone https://github.com/axes/pos-modular.git
cd pos-modular
./instalar.sh                       # Windows (PowerShell): .\instalar.ps1
cd backend && source .venv/bin/activate && python -m app
```

El instalador compila la interfaz, crea el entorno de Python, instala dependencias, copia `backend/.env.example` a
`backend/.env` si no existe y ejecuta `python -m app init`, que prepara la base y pide usuario y contraseña del primer
administrador. No carga datos de ejemplo.

Instalación manual (equivalente):

```bash
npm install && npm run build        # genera dist/ (la interfaz)
cd backend
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app init                  # base de datos y primer administrador
python -m app                       # escucha en 0.0.0.0:8000
```

Al iniciar, la consola muestra las dos direcciones:

```
POS Modular — este PC:          http://localhost:8000
POS Modular — otros terminales: http://192.168.1.10:8000
```

Para actualizar: `python -m app respaldo`, luego `git pull`, `npm run build`, `pip install -r requirements.txt` y
reiniciar `python -m app` (las migraciones pendientes se aplican solas al arrancar).

### Respaldos

`python -m app respaldo` crea `backend/respaldos/respaldo-pos-AAAAMMDD-HHMMSS.zip` con la base de datos y las imágenes.
Se puede ejecutar con el servidor funcionando. Recomendado: al cerrar cada jornada y antes de actualizar; copie el .zip
fuera del PC servidor (pendrive o nube). Para restaurar: detener el servidor, reemplazar `backend/pos.db` por el `pos.db`
del .zip y `backend/media/` por la carpeta `media/` del .zip.

## Requisitos de red

- **IP fija del servidor:** reservar la IP en el router (reserva DHCP) para que los terminales no pierdan la dirección.
- **Firewall:** permitir conexiones entrantes al puerto 8000 en el PC servidor (en Windows: regla de entrada TCP 8000).
- **WSL2 (Windows):** por defecto, un servidor dentro de WSL solo es accesible desde el mismo PC. Para que otros
  terminales lo alcancen, activar la red en modo *mirrored* en `%UserProfile%\.wslconfig`:

  ```ini
  [wsl2]
  networkingMode=mirrored
  ```

  y reiniciar con `wsl --shutdown`. Alternativa: ejecutar el servidor con Python instalado directamente en Windows.
- **Ventas sin internet:** la venta y el pago se registran en el servidor local. Las boletas (Blueline) y el
  registro en Softland quedan en cola y se envían cuando vuelve la conexión. Transbank opera en su propia máquina.

## Configuración (variables `POS_`, archivo `backend/.env`)

| Variable | Por defecto | Uso |
|---|---|---|
| `POS_HOST` | `0.0.0.0` | Interfaz de red; `127.0.0.1` restringe al propio PC |
| `POS_PORT` | `8000` | Puerto |
| `POS_DATABASE_URL` | `sqlite:///./pos.db` | Base de datos; PostgreSQL si se necesita más carga |
| `POS_FRONTEND_DIST` | `../dist` | Carpeta de la interfaz compilada |
| `POS_ZONA_HORARIA` | `America/Santiago` | Zona en que se muestran fechas y se interpretan los filtros por día |
| `POS_SEED_ON_STARTUP` | `false` | `true` solo en demostraciones: carga datos de ejemplo si la base está vacía |
| `POS_ADMIN_PASSWORD` | `admin1234` | Contraseña del admin demo creado por la semilla |
| `POS_JWT_SECRET` | (vacío) | Clave de los tokens; si está vacía se genera y se guarda en `backend/.jwt_secret` |

## Integraciones

Completar en `backend/.env` las variables `POS_BLUELINE_*`, `POS_DTE_*`, `POS_SOFTLAND_*`, `POS_ERP_*` y `POS_SMTP_*`
(ver `backend/.env.example`). Mientras estén vacías, cada integración funciona en modo simulado.
Usar endpoints `https` en producción cuando el proveedor lo permita.

Después del pago, al generar la boleta se ejecutan tres pasos, cada uno con su estado:

| Paso | Qué hace | Depende de |
|---|---|---|
| Boleta (Blueline) | Pide folio y timbre (TED). El folio se guarda apenas se obtiene. | — |
| Softland | Registra la boleta con su folio mediante API-Bridges-Write (base `prueba` o `devir`). | Boleta emitida |
| Email | Envía la boleta en PDF al email del cliente (solo si se registró uno). | Boleta emitida |

- Si un paso falla, los demás siguen y el paso queda en la cola, que lo reintenta automáticamente.
- En la caja (pantalla de la venta pagada o *Ventas del turno*) y en `/admin` → *Ventas e integraciones* se ve el estado
  de cada paso y se puede reintentar **un paso** o **el flujo completo**. Un paso ya completado no se repite.
- El email del cliente se puede agregar o corregir después; al hacerlo se reenvía la boleta.
- La impresión térmica se simula con el **PDF de 80 mm** de la boleta (botón *Imprimir boleta*).
- Si el servidor se detiene a mitad de un envío, al iniciar se libera ese paso para reintentarlo.
- Softland no duplica boletas: API-Bridges-Write rechaza con 409 un folio tipo B que ya existe. Ese caso queda como
  **Revisar en Softland** (sin reintento), porque suele ser un intento anterior que sí quedó registrado aunque su
  respuesta se perdió. Los errores de datos o de configuración (401, 403, 422) tampoco se reintentan solos.
- **Acceso a API-Bridges-Write pendiente de definir.** El POS corre en un laptop que en cada evento tiene una IP
  distinta (router móvil). El servicio escucha solo en `127.0.0.1:8010` del servidor `192.168.100.85`, así que esa
  dirección no sirve desde el laptop. Mientras no se defina la forma de acceso, `POS_SOFTLAND_WRITE_URL` queda vacía.
- Con `POS_SOFTLAND_WRITE_URL` vacía el paso Softland funciona en **modo simulado**: aparece como completado
  "(simulado)", pero **no se registra nada en Softland**.
- `POS_SOFTLAND_BASE=prueba` es el valor por defecto. Cambiar a `devir` solo con un token de DEVIR y después de revisar
  una boleta registrada en PRUEBA.

### Anular una venta

En `/admin` → *Ventas e integraciones* → *Ver* → *Anular venta…*. La anulación es por el total y pide motivo, el PIN de
autorización del administrador e indicar si los productos vuelven al stock (si no, se registran como pérdida). Si la venta
tiene boleta emitida, primero se emite la nota de crédito en el sistema tributario y se ingresa su folio. Si la venta ya
estaba en Softland, la nota de crédito también debe registrarse allá.

## Primer uso en producción

1. Ejecutar `python -m app init` (lo hace el instalador) para crear la base y el primer administrador.
2. En `/admin`: crear la sucursal (o copiar un evento anterior), sus cajas y los cajeros con su PIN.
3. Cargar el Excel de stock y precios del evento (SKU, Nombre Producto, Cantidad, Precio Normal, Precio Evento).
4. Cada administrador define su PIN de autorización (vence; rotarlo en cada evento). Se usa para autorizar
   descuentos en la caja y para anular ventas.
5. Completar en `backend/.env` los datos del emisor y, si corresponde, Blueline, Softland y el servidor de correo
   (`POS_SMTP_*`); reiniciar el servidor. Sin ellos, boletas, envíos y emails quedan simulados.
6. En cada PC: abrir `http://IP-DEL-SERVIDOR:8000`; el cajero entra con su PIN y elige sucursal y caja.

## Desarrollo (frontend y backend por separado)

```bash
# terminal 1
cd backend && source .venv/bin/activate && uvicorn app.main:app --reload
# terminal 2 (raíz)
npm run dev        # http://localhost:5173
```
