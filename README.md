# POS Modular

**Ventas simples, gestión inteligente.** Sistema de punto de venta para eventos y tiendas
(proyecto de especialidad PEP801, AIEP), con caso de referencia en Devir Chile.

La misma interfaz funciona de dos maneras:

| Modo | Cuándo | Qué muestra |
|---|---|---|
| **Operación (MVP)** | Hay servidor POS (backend) | Caja en `/` y administración en `/admin`, con datos reales |
| **Demostración** | No hay backend (p. ej. Vercel) o se abre con `?demo` | Prototipo navegable con datos ficticios |

Demo pública del MVP con backend: ver [`docs/DESPLIEGUE_RAILWAY.md`](docs/DESPLIEGUE_RAILWAY.md).

## Ejecutar el MVP en local

```bash
npm install && npm run build            # interfaz
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python -m app init --demo               # base de datos y datos de demostración (solo la primera vez)
python -m app                           # http://localhost:8000  (caja)  ·  /admin  ·  /docs (API)
```

Para una instalación real (sin datos de ejemplo) use `./instalar.sh` (Linux/macOS/WSL) o `instalar.ps1` (Windows):
compila la interfaz, instala dependencias y crea el primer administrador. Detalle en [`docs/DESPLIEGUE.md`](docs/DESPLIEGUE.md).

Credenciales de demostración: administrador `admin` / `admin1234`; cajeros `cajero1` (PIN `1234`) y
`cajero2` (PIN `5678`). Antes de autorizar descuentos, el administrador define su PIN de autorización en `/admin`.

Para desarrollar la interfaz con recarga automática: backend con `uvicorn app.main:app --reload` y, en la raíz,
`npm run dev` (http://localhost:5173; `/api` se redirige al backend).

## Estructura del repositorio y despliegues

| Carpeta | Contenido | Despliegue |
|---|---|---|
| raíz (`src/`) | Interfaz React + Vite: `src/pos/caja`, `src/pos/admin` y el prototipo de demostración | Vercel (modo demostración) y servidor POS |
| [`backend/`](backend/README.md) | API FastAPI + base de datos | PC servidor en la red local, que además publica el frontend |
| [`docs/`](docs/) | [Despliegue en red local](docs/DESPLIEGUE.md) y [registro de decisiones](docs/DECISIONES.md) | — |

En operación, un PC ejecuta el servidor (y puede ser la Caja 1); las demás cajas abren `http://IP-DEL-SERVIDOR:8000`.

## Requisitos

- Node.js 18 o superior (probado con Node 22) y npm.

## Instalación y ejecución local

```bash
npm install
npm run dev        # abre http://localhost:5173
```

Para generar y probar la versión compilada:

```bash
npm run build
npm run preview    # http://localhost:4173
```

## Tecnologías

React 19 · Vite · Tailwind CSS 4 · lucide-react (iconos) · fuente Inter (paquete local, sin CDN).

## Pantallas

| Pantalla | Descripción |
|---|---|
| Acceso simulado | Elegir Cajero, Administrador o Autoatención (sin autenticación). |
| POS asistido | Catálogo (búsqueda, categorías, código de barras simulado) + panel de venta actual. |
| Cobro simulado | Resumen, total, tarjeta/efectivo, aprobar o rechazar (simulado). |
| Resultado | Operación ficticia; documento tributario y ERP marcados como "Integración futura". |
| Tótem de autoatención | Bienvenida → categorías → productos → carrito → confirmación → pago simulado → resultado. |
| Panel administrativo | KPI ficticios, tabla de operaciones e integraciones "No conectado / Futuro". |

## Interacciones disponibles

Navegar entre pantallas y cambiar entre POS asistido / Autoatención / Administración desde la barra superior;
seleccionar categorías; buscar por nombre o SKU; "leer" un código de barras escribiendo un SKU
(p. ej. `JM-5002`) y presionando Enter; agregar, aumentar, disminuir y eliminar productos; cancelar venta;
abrir y cerrar modales; simular pago aprobado o rechazado; iniciar una nueva venta.
Las ventas simuladas aprobadas se agregan a la tabla del panel administrativo mientras la pestaña siga abierta.

## Capturas de evidencia

La carpeta `evidencia/` contiene capturas de las 7 vistas requeridas. Para reproducirlas, abra estas URL
(atajos solo de demostración que precargan un carro ficticio):

| Vista | URL (con `npm run dev`) |
|---|---|
| 1. POS asistido | `/?view=cashier` |
| 2. POS con productos en el carrito | `/?view=cashier-cart` |
| 3. Cobro simulado | `/?view=cashier-payment` (rechazo: `cashier-rejected`) |
| 4. Resultado de pago simulado | `/?view=cashier-result` |
| 5. Bienvenida del tótem | `/?view=kiosk` |
| 6. Catálogo de autoatención | `/?view=kiosk-catalog` (también `kiosk-cart`, `kiosk-confirm`, `kiosk-payment`, `kiosk-result`) |
| 7. Panel administrativo | `/?view=admin` |

Sugerencia: capturar el POS en 1440×900 y el tótem en una ventana de al menos 760×1100 (se escala para
caber en la ventana).

## Estructura

```
src/
  App.jsx                    navegación entre modos y registro de ventas simuladas
  data/                      productos y operaciones ficticias
  hooks/                     useCart (estado local del carro), useFitScale
  lib/                       formato CLP, ventas simuladas, iconos
  components/                Button, Badge, Modal, QtyControl, ProductImage, TopBar, ResultSummary, ...
  screens/
    LoginScreen.jsx
    cashier/                 Catalog, CartPanel, PaymentModal, CashierScreen
    kiosk/KioskScreen.jsx
    admin/AdminScreen.jsx
```

## Elementos exclusivamente visuales o simulados

- Login sin credenciales; la selección solo cambia la interfaz mostrada.
- Catálogo, precios, SKU, disponibilidad e imágenes (ilustraciones planas por categoría) ficticios.
- Pago aprobado/rechazado: botones que simulan el resultado; no hay Transbank ni procesamiento de pagos.
- Número de operación (`SIM-00xxxx`), horas y operaciones del panel: ficticios.
- Documento tributario (Blueline) y sincronización ERP: solo etiquetas "No emitido / No sincronizado — Integración futura".
- El prototipo nunca muestra una boleta válida ni afirma que exista una operación real.

## Fuera de alcance

Backend, base de datos, autenticación y permisos reales, integraciones con Transbank, Blueline y ERP,
emisión de documentos tributarios, gestión de caja real, inventario, usuarios, persistencia y despliegue a producción.
