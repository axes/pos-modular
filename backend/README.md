# POS Modular — Backend (FastAPI)

Backend del MVP de POS Modular. Proyecto académico PEP801 (AIEP).
Integraciones externas (Transbank, Blueline, ERP) **simuladas** en esta etapa.

## Requisitos
Python 3.10 o superior (`python3 --version`).

## Ejecutar en local

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m app init --demo          # crea la base, aplica migraciones y carga datos de demostración (una vez)
uvicorn app.main:app --reload      # desarrollo: http://localhost:8000
python -m app                      # red local: escucha en 0.0.0.0 y muestra la IP para otros terminales
```

Comandos del servidor (desde `backend/`):

| Comando | Qué hace |
|---|---|
| `python -m app` | Inicia el servidor (aplica migraciones pendientes al arrancar). |
| `python -m app init` | Instalación nueva: crea `.env` desde `.env.example` si falta, prepara la base y pide el primer administrador. Sin datos de demostración. |
| `python -m app init --demo` | Igual, pero carga la sucursal, productos y usuarios de demostración. |
| `python -m app init --usuario U --password P` | Crea el administrador sin preguntas (para scripts). |
| `python -m app migrar` | Actualiza el esquema de la base a la última versión. |
| `python -m app respaldo [--destino DIR]` | Crea `respaldos/respaldo-pos-AAAAMMDD-HHMMSS.zip` con la base y las imágenes, aunque el servidor esté vendiendo. |

Si existe `../dist` (frontend compilado con `npm run build`), el servidor también publica la interfaz en `/`.
Guía de operación en red local: [`docs/DESPLIEGUE.md`](../docs/DESPLIEGUE.md).

- Documentación interactiva (OpenAPI): http://localhost:8000/docs
- El esquema se administra con **Alembic** (`migrations/`). Al iniciar se aplican las migraciones pendientes; una base creada
  con una versión anterior (sin migraciones) se reconoce y se actualiza sin perder datos.
- Tras cambiar `app/models.py`: `alembic revision --autogenerate -m "descripcion"`, revisar el archivo generado en
  `migrations/versions/` y subirlo junto al cambio. La prueba `test_migraciones_crean_el_esquema_de_los_modelos` falla si falta.

## Pruebas y calidad

```bash
pytest          # pruebas automatizadas
ruff check .    # lint
```

## Conceptos

| Concepto | Qué es |
|---|---|
| **Sucursal** | Evento, tienda o ubicación (p. ej. "Colegio San José 2026"). Agrupa cajas, surtido, stock, turnos y ventas. Se puede crear copiando la configuración de otra. |
| **Surtido** | Productos habilitados en la sucursal, con **stock**, **precio normal** y **precio de evento** propios. Solo estos se venden en esa sucursal. |
| **Caja (terminal)** | Equipo de la sucursal (Caja 1, Caja 2…). Una persona por caja. |
| **Turno** | Sesión del cajero en una caja; el monto inicial y la cuadratura son opcionales. |
| **Movimiento de stock** | Registro auditable de cada cambio: carga Excel, incremento, decremento con motivo, venta o anulación. |

## Flujo del cajero

1. `POST /api/v1/auth/caja/login` (usuario + PIN de 4 dígitos)
2. `GET /api/v1/caja/opciones` → sucursales activas y sus cajas (indica si están en uso)
3. `POST /api/v1/caja/seleccionar` → token de la caja elegida
4. `POST /api/v1/caja/turno` (monto inicial opcional; si ya estaba abierto, lo retoma)
5. Venta: crear, agregar por **código de barras o SKU**, ajustar cantidades
6. Descuento adicional: `PUT …/items/{id}/precio` con **usuario y PIN de autorización de un administrador**
7. **PAGAR**: tarjeta (código de transacción del voucher Transbank) o efectivo (monto recibido → vuelto)
8. **Generar boleta** (`POST …/boleta`): Blueline (folio + TED). Si no hay internet queda en cola.
9. El envío a Softland se hace automáticamente después de la boleta (con reintentos).

Si el sistema registra menos stock que el físico, la sucursal puede permitir vender igual: la venta queda
**con observación** para revisarla en el informe del evento (configurable con `permitir_venta_sin_stock`).

## Credenciales de demostración (semilla)

| Rol | Usuario | Clave |
|---|---|---|
| Administrador | `admin` | `admin1234` (`POS_ADMIN_PASSWORD`). Debe definir su PIN de autorización en `/admin/yo/pin-autorizacion`. |
| Cajero | `cajero1` / `cajero2` | PIN `1234` / `5678` |

Se cargan con `python -m app init --demo` o con `POS_SEED_ON_STARTUP=true` (solo demostraciones, como Railway).
En una instalación real se usa `python -m app init`, que no crea datos de ejemplo.

## Integraciones (Blueline y Softland)

Se configuran en `backend/.env` (ver `.env.example`). **Las URLs, el token y los datos del emisor no se suben
al repositorio.** Sin URLs, el sistema funciona en **modo simulado** (folio 9000xx, sin PDF) y lo indica.

- Neto e IVA: `neto = round(total / 1,19)`, `IVA = total − neto`; el neto se reparte por línea para que cuadre.
- El folio se guarda apenas se obtiene; si falla la generación de la boleta se reintenta con el mismo folio.
- `GET /api/v1/estado/conexiones`: semáforo de internet, Blueline y Softland (verificación TCP en caché,
  no consume las APIs; para Softland se usa `GET /api/v1/write/health`, que no pide token ni abre SQL).

### Softland (API-Bridges-Write)

El registro en Softland lo hace el servicio **API-Bridges-Write** (contrato del PR #22 de `axes/API-Bridges`), que
recibe boletas simples ya emitidas en Blueline:

- `POST {POS_SOFTLAND_WRITE_URL}/api/v1/write/{POS_SOFTLAND_BASE}/boletas-simples` con `Authorization: Bearer abw_…`.
  `POS_SOFTLAND_BASE` es `prueba` (por defecto) o `devir`, y debe coincidir con la base del token.
- Cuerpo: `folio`, `fecha` (AAAA-MM-DD, la de emisión de la boleta), `cod_bodega`, `cod_aux`, `cod_vendedor`,
  `oc_numero` (correlativo de la venta en el POS, como texto), `email_cliente`, `neto_afecto`, `iva`, `total`,
  `sub_total` y `productos` (`cod_prod`, `cantidad`, `precio_unitario` neto con hasta 4 decimales, `descripcion`).
  No lleva `usuario`: el servicio lo toma del token. El armado está en `services/documentos.payload_softland`.
- Antes de enviar, el POS valida el cuerpo con las mismas reglas del servicio (`integraciones/softland.validar`):
  largos, espacios, fecha de hasta 60 días, 1 a 40 líneas y cuadratura. Un error ahí no se reintenta.
- Respuestas: **201** guarda `nro_int` (correlativo interno de Softland) junto al folio. **409** (el folio ya existe)
  no se cuenta como registro nuevo: el paso queda en **Revisar en Softland** y no se reintenta. **503**
  (`SOFTLAND_OCUPADO`, `SOFTLAND_NO_DISPONIBLE`, `ESCRITURA_DESHABILITADA`), sin conexión o sin respuesta: la cola
  reintenta con el mismo cuerpo. **401, 403, 413 y 422**: el paso queda en error sin reintento automático hasta que
  se corrija el dato o la configuración y el administrador lo reintente.
- El token y el email del cliente no se escriben en logs ni en los mensajes de error.
- **Acceso pendiente:** el POS corre en un laptop que en cada evento tiene otra IP (router móvil), y el servicio escucha
  solo en `127.0.0.1:8010` del servidor `192.168.100.85`. Todavía no está definido cómo llegará el laptop al servicio,
  por eso `POS_SOFTLAND_WRITE_URL` queda vacía por defecto.
- **Modo simulado** (`POS_SOFTLAND_WRITE_URL` vacía): el paso Softland se marca como completado "(simulado)", pero
  **no se registra nada en Softland**. Esas boletas no quedan en el ERP.

## Endpoints principales

Documentación completa e interactiva en `/docs`.

| Área | Rutas |
|---|---|
| Autenticación | `POST /auth/admin/login`, `POST /auth/caja/login`, `GET /caja/opciones`, `POST /caja/seleccionar` |
| Caja | `GET /caja/sesion`, `POST /caja/turno`, `POST /caja/turno/cerrar`, `GET /caja/catalogo`, `/caja/ventas/…` (items, precio, pagar, cancelar, boleta, `boleta.pdf`, `email`, `integraciones/reintentar?paso=`) |
| Estado | `GET /estado/conexiones`, `GET /health` |
| Admin · organización | `/admin/sucursales` (crear con `copiar_de`), `/admin/sucursales/{id}/terminales`, `/admin/usuarios`, `/admin/yo/pin-autorizacion` |
| Admin · catálogo | `/admin/categorias`, `/admin/productos` (+ `/imagen`, `/importar`) |
| Admin · surtido y stock | `/admin/sucursales/{id}/surtido`, `/stock/ajustes`, `/stock/movimientos`, `/cargas/previsualizar`, `/cargas/confirmar`, `/admin/cargas/plantilla` |
| Admin · ventas e informes | `/admin/ventas` (`anular` con PIN y nota de crédito, revisar observación, `boleta.pdf`, `email`, `integraciones/reintentar?paso=todos\|boleta\|softland\|email`), `/admin/turnos`, `/admin/integraciones/pendientes`, `/admin/integraciones/procesar`, `/admin/sucursales/{id}/reporte`, `/reporte.xlsx` |

Todas las rutas llevan el prefijo `/api/v1`. Errores: `409` regla de negocio, `422` datos inválidos, `401` sin
sesión, `403` sin permiso, `404` no existe; siempre con `{"detail": "mensaje"}`.

## Estructura

```
app/
  main.py        aplicación, CORS, errores y publicación del frontend
  security.py    hash de contraseñas/PIN y tokens JWT
  tiempo.py      zona horaria de operación
  worker.py      cola en segundo plano (boletas pendientes y Softland)
  integraciones/ Blueline, Softland, cálculo de neto/IVA y semáforo de conexiones
  deps.py        sesión de base de datos y usuario autenticado por rol
  __main__.py    comandos: servidor, init, migrar, respaldo (python -m app …)
  migraciones.py aplica las migraciones de Alembic (migrations/)
  errors.py      errores de dominio
  config.py      configuración por variables de entorno (prefijo POS_)
  db.py          motor y sesión SQLAlchemy
  models.py      modelo de datos (ER del Entregable II)
  seed.py        datos de demostración
  schemas/       contratos de entrada/salida (Pydantic)
  services/      reglas de negocio y consultas
  routers/       endpoints HTTP
tests/           pruebas pytest (base SQLite en memoria)
```
