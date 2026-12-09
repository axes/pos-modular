# Registro de decisiones — POS Modular

Cada entrada indica qué cambió, por qué y qué documento académico habrá que ajustar.
Sirve como insumo para actualizar los entregables de PEP801.

---

## D-001 · 2026-12-01 · Prototipo frontend sin backend
- **Decisión:** construir un prototipo navegable (React, Vite, Tailwind) con datos ficticios y operaciones simuladas, publicado en Vercel.
- **Motivo:** contar con evidencia visual del diseño para el Avance 2 dentro del plazo.
- **Documentos:** ya reflejado en Semana 6.

## D-002 · 2026-12-08 · El prototipo evoluciona a MVP productivo
- **Decisión:** el prototipo no se descarta; pasa a ser la base del MVP. Se agrega un backend en el mismo repositorio y el frontend se conecta de forma gradual, manteniendo el modo demostración.
- **Motivo:** reutilizar las interfaces ya validadas visualmente y avanzar hacia las funcionalidades esenciales comprometidas (productos, ventas, caja, usuarios).
- **Documentos a ajustar:** Semana 6 (dice "sin backend ni base de datos"); sección de ajuste de parámetros y registro de supervisión.

## D-003 · 2026-12-08 · Stack del backend
- **Decisión:** Python + FastAPI, SQLAlchemy 2, Pydantic v2, SQLite en desarrollo (diseño compatible con PostgreSQL para el servidor local), pytest y ruff.
- **Motivo:** desarrollo rápido, documentación OpenAPI automática y pruebas sencillas; SQLite no requiere instalación para revisión académica.
- **Documentos a ajustar:** cadena de suministro tecnológica (Semana 6) y herramientas del proyecto.

## D-004 · 2026-12-08 · Modelo de datos según el ER del Entregable II, con agregados
- **Decisión:** se implementan las 8 entidades del diagrama (Usuario, Producto, Caja, Venta, DetalleVenta, Pago, DocumentoTributario, SincronizacionERP). Se agregan: tabla Categoría, `origen` en Venta (cajero/tótem), `proveedor` y `clave_idempotencia` en Pago, `intento` en SincronizacionERP y un documento tributario único por venta.
- **Motivo:** soportar el catálogo por categorías del prototipo y las reglas de no duplicidad y reintentos ya definidas en el diseño.
- **Documentos a ajustar:** modelo preliminar de datos del Entregable II (mencionar los campos agregados).

## D-005 · 2026-12-08 · Montos en CLP enteros calculados en el servidor
- **Decisión:** precios, subtotales y totales se guardan como enteros en pesos chilenos y siempre los calcula el backend.
- **Motivo:** evitar errores de redondeo y no confiar en totales enviados por el cliente.

## D-006 · 2026-12-08 · Tablas creadas al iniciar; migraciones después
- **Decisión:** en el incremento 1 las tablas se crean al iniciar la aplicación. Alembic se incorpora cuando el modelo se estabilice.
- **Motivo:** acelerar el primer incremento sin perder trazabilidad; deuda técnica registrada.

## D-007 · 2026-12-08 · Monorepo con dos despliegues
- **Decisión:** frontend (raíz) y backend (`backend/`) en el mismo repositorio. Vercel sigue publicando solo el frontend como demostración; en operación, el backend sirve también la interfaz compilada.
- **Motivo:** una sola versión del código, sin desfases entre interfaz y API. Se mantuvo el frontend en la raíz para no romper la configuración de Vercel.
- **Documentos a ajustar:** cadena de suministro tecnológica y descripción de la puesta en marcha (Semana 6).

## D-008 · 2026-12-08 · Operación en red local: servidor + terminales por navegador
- **Decisión:** un PC ejecuta el servidor (puede ser también la Caja 1); las demás cajas y tótems se conectan por IP desde el navegador, sin instalar nada. Topología alternativa: servidor dedicado. Guía en `docs/DESPLIEGUE.md`.
- **Motivo:** concreta la arquitectura cliente-servidor en red local del Entregable II con el menor costo de instalación por terminal.
- **Documentos a ajustar:** arquitectura general (Entregable II), requisitos de red y riesgos (conectividad, IP fija, firewall).

## D-009 · 2026-12-08 · Caja por terminal y reglas de venta
- **Decisión:** cada terminal abre su propia caja y no puede tener dos abiertas; no se cierra una caja con ventas en curso; no se vende con caja cerrada; el precio se congela al agregar el producto; máximo 9 unidades por producto; productos agotados no se venden; una venta cancelada no se modifica.
- **Motivo:** trazabilidad de la caja por terminal y consistencia de totales.
- **Documentos a ajustar:** diseño funcional de módulos (Caja, Ventas) y casos de prueba.

## D-010 · 2026-12-08 · SQLite en modo WAL para varios terminales
- **Decisión:** SQLite con `journal_mode=WAL`, claves foráneas activas y espera ante bloqueos. PostgreSQL queda como opción si la carga lo requiere.
- **Motivo:** permite lecturas simultáneas desde varias cajas sin instalar un motor de base de datos.
