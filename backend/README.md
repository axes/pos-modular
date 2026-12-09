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
- Al iniciar se crean las tablas en SQLite (`pos.db`) y se cargan los 16 productos de demostración.

## Pruebas y calidad

```bash
pytest          # pruebas automatizadas
ruff check .    # lint
```

## Endpoints disponibles

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Estado del servicio y de la base de datos |
| GET | `/api/v1/categorias` | Categorías del catálogo |
| GET | `/api/v1/productos?q=&categoria=&solo_vendibles=` | Lista y búsqueda por nombre o SKU |
| GET | `/api/v1/productos/{id}` | Detalle de un producto |
| GET | `/api/v1/productos/sku/{sku}` | Lectura de código de barras (coincidencia exacta) |
| POST | `/api/v1/cajas` | Abrir caja en un terminal (`{"terminal": "Caja 1"}`) |
| GET | `/api/v1/cajas?estado=` | Listar cajas |
| GET | `/api/v1/cajas/{id}` | Estado y resumen de ventas de la caja |
| POST | `/api/v1/cajas/{id}/cerrar` | Cerrar caja (sin ventas en curso) |
| POST | `/api/v1/ventas` | Crear venta en una caja abierta |
| GET | `/api/v1/ventas?id_caja=&estado=` | Listar ventas |
| GET | `/api/v1/ventas/{id}` | Detalle de la venta con total calculado |
| POST | `/api/v1/ventas/{id}/items` | Agregar unidades por `id_producto` o `sku` |
| PUT | `/api/v1/ventas/{id}/items/{id_producto}` | Fijar cantidad (0 elimina) |
| DELETE | `/api/v1/ventas/{id}/items/{id_producto}` | Quitar producto |
| POST | `/api/v1/ventas/{id}/cancelar` | Cancelar venta |

Errores de regla de negocio responden `409` (p. ej. caja cerrada, producto agotado), datos inválidos `422`
y recursos inexistentes `404`, siempre con `{"detail": "mensaje"}`.

## Estructura

```
app/
  main.py        aplicación, CORS, errores y publicación del frontend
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
