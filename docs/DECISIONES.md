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

## D-009 · 2026-12-08 · Caja por terminal y reglas de venta *(reemplazada por D-012)*
- **Decisión:** cada terminal abre su propia caja y no puede tener dos abiertas; no se cierra una caja con ventas en curso; no se vende con caja cerrada; el precio se congela al agregar el producto; máximo 9 unidades por producto; productos agotados no se venden; una venta cancelada no se modifica.
- **Motivo:** trazabilidad de la caja por terminal y consistencia de totales.
- **Documentos a ajustar:** diseño funcional de módulos (Caja, Ventas) y casos de prueba.

## D-010 · 2026-12-08 · SQLite en modo WAL para varios terminales
- **Decisión:** SQLite con `journal_mode=WAL`, claves foráneas activas y espera ante bloqueos. PostgreSQL queda como opción si la carga lo requiere.
- **Motivo:** permite lecturas simultáneas desde varias cajas sin instalar un motor de base de datos.

## D-011 · 2026-12-08 · Sucursal como contexto de operación
- **Decisión:** se incorpora la entidad **Sucursal** (tipo evento, tienda u otro, con fechas). Terminales, stock, turnos y ventas pertenecen a una sucursal, de modo que al terminar un evento todo queda asociado a él para su revisión.
- **Motivo:** las ventas en ferias y eventos se analizan por evento; es el término estándar en sistemas POS (p. ej. Vitepos).
- **Documentos a ajustar:** modelo de datos y diseño funcional (nuevo módulo Sucursales); alcance del MVP.

## D-012 · 2026-12-08 · La caja es la vista del cajero; se reemplaza "Caja" por Terminal + Turno
- **Decisión:** la "caja" deja de ser una entidad que se abre por terminal. Ahora hay **Terminales** (Caja 1, Caja 2, Tótem 1) y **Turnos**: el cajero inicia sesión en un terminal, abre su turno con efectivo inicial y lo cierra con cuadratura (esperado vs. contado). Un turno abierto por terminal y por cajero.
- **Motivo:** responder quién vendió qué, dónde y cuándo, y cuadrar el efectivo por turno.
- **Documentos a ajustar:** entidad Caja del ER (pasa a Terminal y Turno), módulo Caja y casos de prueba.

## D-013 · 2026-12-08 · Stock por sucursal con movimientos auditables
- **Decisión:** cada sucursal tiene su stock. Cambios permitidos: asignación inicial (una vez por producto), incrementos y decrementos manuales solo por administradores; los decrementos exigen motivo (merma, daño, pérdida, devolución a bodega, corrección de conteo u otro con observación). Ventas y anulaciones generan movimientos automáticos. Cada movimiento guarda usuario, fecha, cantidad y saldo resultante. El stock no puede quedar negativo.
- **Motivo:** controlar productos dañados o mermados, que no deben venderse, y permitir la revisión posterior.
- **Documentos a ajustar:** nuevo módulo de inventario por sucursal en el diseño funcional y en el modelo de datos.

## D-014 · 2026-12-08 · El stock se descuenta al confirmar el pago
- **Decisión:** el carrito no reserva stock; se valida al agregar (no más de lo disponible) y se descuenta de forma atómica al aprobarse el pago. Si otra caja vendió antes, el pago se rechaza por stock insuficiente sin descontar nada.
- **Motivo:** evitar bloqueos por carritos abandonados manteniendo la consistencia entre varias cajas.

## D-015 · 2026-12-08 · Accesos separados: /admin con contraseña y caja con PIN
- **Decisión:** dos perfiles y dos inicios de sesión. Administrador: usuario y contraseña (mín. 8 caracteres). Cajero: usuario, PIN de 4 a 6 dígitos y terminal. Tokens JWT con expiración; contraseñas y PIN con hash PBKDF2; bloqueo de 5 minutos tras 5 intentos fallidos. El cajero solo ve las ventas de su terminal; las anulaciones y los ajustes de stock son exclusivos del administrador.
- **Motivo:** separar operación y gestión; un PIN es rápido en pantallas táctiles.
- **Documentos a ajustar:** módulo Usuarios y perfiles; riesgos de seguridad (credenciales demo, PIN).

## D-016 · 2026-12-08 · Pago simulado en el servidor y anulación con motivo
- **Decisión:** el pago se registra en el servidor con resultado simulado (aprobado o rechazado), identificador `SIM-…` y clave de idempotencia para no cobrar dos veces. Un administrador puede anular una venta pagada indicando motivo; el stock se repone con un movimiento de anulación.
- **Motivo:** completar el flujo del MVP (Semana 5) sin depender de Transbank, manteniendo trazabilidad.

## D-017 · 2026-12-08 · Hora de Chile configurable
- **Decisión:** las fechas se guardan en UTC y la API las presenta en la zona de operación `POS_ZONA_HORARIA` (por defecto `America/Santiago`, con su desfase `-03:00` o `-04:00`). Los filtros por día (ventas del 8 de diciembre) usan días chilenos. `/health` informa la zona y la hora local del servidor.
- **Motivo:** el sistema opera en Chile; reportes y cierres deben coincidir con la hora local, también al cambiar el horario de verano e invierno. Guardar en UTC evita ambigüedades en esos cambios.
