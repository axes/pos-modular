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
cp .env.example .env               # opcional
uvicorn app.main:app --reload      # desarrollo: http://localhost:8000
python -m app                      # red local: escucha en 0.0.0.0 y muestra la IP para otros terminales
```

Si existe `../dist` (frontend compilado con `npm run build`), el servidor también publica la interfaz en `/`.
Guía de operación en red local: [`docs/DESPLIEGUE.md`](../docs/DESPLIEGUE.md).

- Documentación interactiva (OpenAPI): http://localhost:8000/docs
- Al iniciar se crean las tablas en SQLite (`pos.db`) y se cargan los datos de demostración.
- **Si actualizas desde una versión anterior, borra `pos.db`**: el modelo cambió y aún no hay migraciones.

## Pruebas y calidad

```bash
pytest          # pruebas automatizadas
ruff check .    # lint
```

## Conceptos

| Concepto | Qué es |
|---|---|
| **Sucursal** | Evento, tienda o ubicación (p. ej. "Feria del Libro 2027"). Agrupa terminales, stock, turnos y ventas. |
| **Terminal** | Equipo de la sucursal: caja (venta asistida) o tótem. |
| **Turno** | Sesión de un cajero en un terminal: apertura con efectivo inicial, ventas y cierre con cuadratura. |
| **Stock** | Cantidad por producto en cada sucursal. Todo cambio queda en un movimiento auditable. |

## Credenciales de demostración (semilla)

| Rol | Usuario | Clave | Dónde |
|---|---|---|---|
| Administrador | `admin` | `admin1234` (cambiar con `POS_ADMIN_PASSWORD`) | `/api/v1/auth/admin/login` |
| Cajero | `cajero1` / `cajero2` | PIN `1234` / `5678` | `/api/v1/auth/caja/login` (+ terminal) |

La semilla crea la sucursal "Tienda Demo" con Caja 1, Caja 2 y Tótem 1, y stock inicial. **En producción usar
`POS_SEED_ON_STARTUP=false`** y crear los usuarios reales desde administración.

## Endpoints

Todas las rutas `/admin` y `/caja` requieren `Authorization: Bearer <token>` del rol correspondiente.

**Autenticación y públicos**

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/api/v1/auth/admin/login` | Usuario + contraseña → token de administrador |
| POST | `/api/v1/auth/caja/login` | Usuario + PIN + `id_terminal` → token de cajero |
| GET | `/api/v1/terminales` | Terminales activos (para configurar cada PC como Caja 1, Caja 2…) |
| GET | `/api/v1/categorias`, `/api/v1/productos`, `/api/v1/productos/{id}`, `/api/v1/productos/sku/{sku}` | Catálogo sin stock |
| GET | `/health` | Estado del servicio |

**Caja (cajero)** — opera siempre sobre el terminal y la sucursal de su sesión

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/v1/caja/sesion` | Cajero, terminal, sucursal y turno abierto |
| POST | `/api/v1/caja/turno` | Abrir turno (`monto_inicial`) |
| POST | `/api/v1/caja/turno/cerrar` | Cerrar turno (`monto_contado`) → cuadratura |
| GET | `/api/v1/caja/catalogo?q=&categoria=&solo_vendibles=` | Productos con stock de la sucursal |
| POST / GET | `/api/v1/caja/ventas` | Crear venta / ventas del turno |
| GET | `/api/v1/caja/ventas/{id}` | Detalle |
| POST | `/api/v1/caja/ventas/{id}/items` | Agregar por `id_producto` o `sku` |
| PUT / DELETE | `/api/v1/caja/ventas/{id}/items/{id_producto}` | Fijar cantidad / quitar |
| POST | `/api/v1/caja/ventas/{id}/cancelar` | Cancelar (no toca stock) |
| POST | `/api/v1/caja/ventas/{id}/pagar` | Pago **simulado** (`medio`, `resultado`, `clave_idempotencia`); si se aprueba descuenta stock |

**Administración**

| Método | Ruta | Descripción |
|---|---|---|
| GET / POST | `/api/v1/admin/sucursales` | Listar / crear sucursal (evento, tienda, otro) |
| GET / PATCH | `/api/v1/admin/sucursales/{id}` | Ver / editar, cerrar o reabrir |
| GET / POST | `/api/v1/admin/sucursales/{id}/terminales` | Terminales de la sucursal |
| PATCH | `/api/v1/admin/terminales/{id}` | Renombrar o desactivar terminal |
| GET / POST / PATCH | `/api/v1/admin/usuarios` | Cajeros (PIN) y administradores (contraseña) |
| GET | `/api/v1/admin/sucursales/{id}/stock` | Stock y disponibilidad |
| POST | `/api/v1/admin/sucursales/{id}/stock/ajustes` | Asignación inicial, incremento o decremento con motivo |
| GET | `/api/v1/admin/sucursales/{id}/stock/movimientos` | Auditoría de movimientos |
| GET | `/api/v1/admin/turnos`, `/api/v1/admin/turnos/{id}` | Turnos con cuadratura |
| GET | `/api/v1/admin/ventas?id_sucursal=&id_turno=&estado=&desde=&hasta=` | Ventas |
| POST | `/api/v1/admin/ventas/{id}/anular` | Anular venta pagada con motivo (repone stock) |
| GET | `/api/v1/admin/sucursales/{id}/resumen` | Total vendido, por medio de pago y unidades |

Errores de regla de negocio responden `409`, datos inválidos `422`, sin sesión `401`, sin permiso `403` y
recursos inexistentes `404`, siempre con `{"detail": "mensaje"}`.

## Estructura

```
app/
  main.py        aplicación, CORS, errores y publicación del frontend
  security.py    hash de contraseñas/PIN y tokens JWT
  deps.py        sesión de base de datos y usuario autenticado por rol
  __main__.py    arranque en red local (python -m app)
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
