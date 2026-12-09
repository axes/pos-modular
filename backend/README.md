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
uvicorn app.main:app --reload      # http://localhost:8000
```

- Documentación interactiva (OpenAPI): http://localhost:8000/docs
- Al iniciar se crean las tablas en SQLite (`pos.db`) y se cargan los 16 productos de demostración.

## Pruebas y calidad

```bash
pytest          # pruebas automatizadas
ruff check .    # lint
```

## Endpoints disponibles (incremento 1)

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/health` | Estado del servicio y de la base de datos |
| GET | `/api/v1/categorias` | Categorías del catálogo |
| GET | `/api/v1/productos?q=&categoria=&solo_vendibles=` | Lista y búsqueda por nombre o SKU |
| GET | `/api/v1/productos/{id}` | Detalle de un producto |
| GET | `/api/v1/productos/sku/{sku}` | Lectura de código de barras (coincidencia exacta) |

## Estructura

```
app/
  main.py        aplicación, CORS y arranque
  config.py      configuración por variables de entorno (prefijo POS_)
  db.py          motor y sesión SQLAlchemy
  models.py      modelo de datos (ER del Entregable II)
  seed.py        datos de demostración
  schemas/       contratos de entrada/salida (Pydantic)
  services/      reglas de negocio y consultas
  routers/       endpoints HTTP
tests/           pruebas pytest (base SQLite en memoria)
```
