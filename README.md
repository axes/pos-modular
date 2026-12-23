# POS Modular

**Ventas simples, gestión inteligente.** Sistema de punto de venta para eventos y tiendas
(proyecto de especialidad PEP801, AIEP), con caso de referencia en Devir Chile.

| | |
|---|---|
| MVP en línea (staging) | https://pos-modular-production-5090d4e0.up.railway.app · administración en `/admin` |
| Prototipo de demostración | https://pos-modular-ten.vercel.app (sin backend, datos ficticios) |
| Repositorio | https://github.com/axes/pos-modular |

## Qué hace el MVP

- **Caja** (`/`): ingreso del cajero con PIN, elección de sucursal y caja, venta por catálogo, búsqueda, lector de
  código de barras (USB/Bluetooth o cámara del teléfono con HTTPS), cobro con tarjeta (código del voucher de la máquina)
  o efectivo con vuelto, cambio de precio con autorización del administrador, venta sin stock con observación,
  apertura y cierre de turno. Funciona en PC, tablet y teléfono.
- **Después del pago**: boleta electrónica (Blueline) → registro en Softland → email al cliente con la boleta en PDF.
  Cada paso muestra su estado y se puede reintentar solo o como flujo completo; la cola reintenta sola.
  La impresión térmica se simula con un PDF de 80 mm.
- **Administración** (`/admin`): sucursales (eventos o tiendas) con copia de configuración, cajas, usuarios, PIN de
  autorización rotativo, catálogo con imágenes, carga de stock y precios desde Excel, ajustes con motivo, historial de
  movimientos, ventas, anulación por el total (con nota de crédito si hay boleta y opción de no devolver al stock),
  informe del evento y exportación a Excel con hoja de reingreso a bodega.
- **Sin internet**: el servidor vive en un PC de la red local; las ventas siguen y las integraciones esperan en cola.
- Integraciones **simuladas** mientras no se configuren sus URL y credenciales en `backend/.env`.

## Instalación

Instalación limpia en el PC servidor (sin datos de ejemplo), con Python 3.10+ y Node.js 18+:

```bash
git clone https://github.com/axes/pos-modular.git && cd pos-modular
./instalar.sh                 # Windows (PowerShell): .\instalar.ps1
cd backend && .venv/bin/python -m app      # Windows: .venv\Scripts\python.exe -m app
```

El instalador compila la interfaz, instala dependencias, crea `backend/.env` y pide el primer administrador.
Las demás cajas abren `http://IP-DEL-SERVIDOR:8000`. Guía completa: [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md).

### Para desarrollar

```bash
npm install && npm run build
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m app init --demo     # base de datos con datos de demostración (solo la primera vez)
python -m app                 # http://localhost:8000 (caja) · /admin · /docs (API)
```

Interfaz con recarga automática: backend con `uvicorn app.main:app --reload` y, en la raíz, `npm run dev`
(http://localhost:5173; `/api` se redirige al backend). Comandos del servidor (`init`, `migrar`, `respaldo`) en
[`backend/README.md`](backend/README.md).

### Credenciales de demostración

| Perfil | Usuario | Clave |
|---|---|---|
| Administrador | `admin` | `admin1234` en local (`python -m app init --demo`). En Railway, la definida en `POS_ADMIN_PASSWORD`. |
| Cajero | `cajero1` / `cajero2` | PIN `1234` / `5678` |

Para autorizar descuentos o anular ventas, el administrador define su **PIN de autorización** en `/admin`.

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `src/pos/caja`, `src/pos/admin` | Interfaz del MVP conectada al backend |
| `src/` (resto) | Prototipo de demostración con datos ficticios (se muestra si no hay backend, o con `?demo`) |
| [`backend/`](backend/README.md) | API FastAPI, base de datos SQLite, migraciones (Alembic) e integraciones |
| [`docs/`](docs/) | [Despliegue en red local](docs/DESPLIEGUE.md), [Railway](docs/DESPLIEGUE_RAILWAY.md), [decisiones](docs/DECISIONES.md) y [mejoras futuras](docs/MEJORAS_FUTURAS.md) |
| `evidencia/` | Capturas del prototipo (raíz) y del MVP (`evidencia/mvp/`) |
| `instalar.sh`, `instalar.ps1` | Instaladores del PC servidor |

Tecnologías: React 19, Vite, Tailwind CSS 4, lucide-react · FastAPI, SQLAlchemy 2, Pydantic 2, Alembic, openpyxl,
fpdf2 · SQLite · Docker (Railway).

## Prototipo de demostración

Cuando la interfaz no encuentra el backend (por ejemplo, en Vercel) muestra el prototipo navegable del Entregable II:
POS asistido, cobro simulado, tótem de autoatención y panel administrativo, todo con datos ficticios y sin operaciones
reales. Atajos para capturar sus vistas (con `npm run dev`): `/?view=cashier`, `cashier-cart`, `cashier-payment`,
`cashier-rejected`, `cashier-result`, `kiosk`, `kiosk-catalog`, `kiosk-cart`, `kiosk-confirm`, `kiosk-payment`,
`kiosk-result` y `admin`.

## Limitaciones conocidas

- La nota de crédito se emite fuera del POS (se registra su folio al anular). Su emisión automática queda para una
  versión siguiente, junto con otras ideas en [`docs/MEJORAS_FUTURAS.md`](docs/MEJORAS_FUTURAS.md) (tareas pendientes y prioridades).
- La cámara como lector requiere HTTPS: funciona en Railway, no en la red local por `http://`.
- Integraciones con Blueline y Softland probadas con servidores simulados; falta validarlas con sus endpoints de prueba.
- El pago con tarjeta se registra con el código del voucher: la integración con Transbank Smart POS requiere su kit de
  desarrollo, al que hoy no hay acceso.
