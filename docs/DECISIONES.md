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

## D-012 · 2026-12-08 · La caja es la vista del cajero; se reemplaza "Caja" por Terminal + Turno *(ajustada por D-019)*
- **Decisión:** la "caja" deja de ser una entidad que se abre por terminal. Ahora hay **Terminales** (Caja 1, Caja 2, Tótem 1) y **Turnos**: el cajero inicia sesión en un terminal, abre su turno con efectivo inicial y lo cierra con cuadratura (esperado vs. contado). Un turno abierto por terminal y por cajero.
- **Motivo:** responder quién vendió qué, dónde y cuándo, y cuadrar el efectivo por turno.
- **Documentos a ajustar:** entidad Caja del ER (pasa a Terminal y Turno), módulo Caja y casos de prueba.

## D-013 · 2026-12-08 · Stock por sucursal con movimientos auditables
- **Decisión:** cada sucursal tiene su stock. Cambios permitidos: asignación inicial (una vez por producto), incrementos y decrementos manuales solo por administradores; los decrementos exigen motivo (merma, daño, pérdida, devolución a bodega, corrección de conteo u otro con observación). Ventas y anulaciones generan movimientos automáticos. Cada movimiento guarda usuario, fecha, cantidad y saldo resultante. El stock no puede quedar negativo.
- **Motivo:** controlar productos dañados o mermados, que no deben venderse, y permitir la revisión posterior.
- **Documentos a ajustar:** nuevo módulo de inventario por sucursal en el diseño funcional y en el modelo de datos.

## D-014 · 2026-12-08 · El stock se descuenta al confirmar el pago *(ampliada por D-020)*
- **Decisión:** el carrito no reserva stock; se valida al agregar (no más de lo disponible) y se descuenta de forma atómica al aprobarse el pago. Si otra caja vendió antes, el pago se rechaza por stock insuficiente sin descontar nada.
- **Motivo:** evitar bloqueos por carritos abandonados manteniendo la consistencia entre varias cajas.

## D-015 · 2026-12-08 · Accesos separados: /admin con contraseña y caja con PIN
- **Decisión:** dos perfiles y dos inicios de sesión. Administrador: usuario y contraseña (mín. 8 caracteres). Cajero: usuario, PIN de 4 a 6 dígitos y terminal. Tokens JWT con expiración; contraseñas y PIN con hash PBKDF2; bloqueo de 5 minutos tras 5 intentos fallidos. El cajero solo ve las ventas de su terminal; las anulaciones y los ajustes de stock son exclusivos del administrador.
- **Motivo:** separar operación y gestión; un PIN es rápido en pantallas táctiles.
- **Documentos a ajustar:** módulo Usuarios y perfiles; riesgos de seguridad (credenciales demo, PIN).

## D-016 · 2026-12-08 · Pago simulado en el servidor y anulación con motivo *(reemplazada por D-022)*
- **Decisión:** el pago se registra en el servidor con resultado simulado (aprobado o rechazado), identificador `SIM-…` y clave de idempotencia para no cobrar dos veces. Un administrador puede anular una venta pagada indicando motivo; el stock se repone con un movimiento de anulación.
- **Motivo:** completar el flujo del MVP (Semana 5) sin depender de Transbank, manteniendo trazabilidad.

## D-017 · 2026-12-08 · Hora de Chile configurable
- **Decisión:** las fechas se guardan en UTC y la API las presenta en la zona de operación `POS_ZONA_HORARIA` (por defecto `America/Santiago`, con su desfase `-03:00` o `-04:00`). Los filtros por día (ventas del 8 de diciembre) usan días chilenos. `/health` informa la zona y la hora local del servidor.
- **Motivo:** el sistema opera en Chile; reportes y cierres deben coincidir con la hora local, también al cambiar el horario de verano e invierno. Guardar en UTC evita ambigüedades en esos cambios.

## D-018 · 2026-12-09 · Surtido, precio y stock por sucursal
- **Decisión:** cada sucursal tiene su surtido (`ProductoSucursal`): solo se venden los productos cargados en ella, con stock, precio normal y precio de evento propios (se cobra el de evento si existe). Un producto puede ocultarse sin borrarse. Se elimina la necesidad de "dejar en borrador" productos y stocks en cero antes de cada evento.
- **Motivo:** operación real de Devir: cada evento lleva una lista acotada de productos y puede tener precios distintos a otra sucursal.
- **Documentos a ajustar:** modelo de datos (nueva entidad), diseño funcional de Productos y Stock.

## D-019 · 2026-12-09 · Ingreso del cajero: PIN de 4 dígitos, luego sucursal y caja
- **Decisión:** el cajero inicia sesión con usuario y PIN de 4 dígitos (lo cambia un administrador) y luego elige la sucursal y la caja, porque puede haber varios eventos en paralelo. Una persona por caja. El inicio de caja (monto inicial) y la cuadratura son opcionales.

## D-020 · 2026-12-09 · Venta sin stock en sistema con observación
- **Decisión:** el cajero verifica físicamente el producto. Si el sistema registra menos stock, la sucursal puede permitir vender igual (configurable; activo por defecto en sucursales nuevas): se advierte en pantalla, el stock puede quedar negativo y la venta queda **con observación** para revisarla en el informe del evento.

## D-021 · 2026-12-09 · Descuentos adicionales autorizados con PIN de administrador
- **Decisión:** el cajero puede bajar el precio unitario de una línea (aplica a todas sus unidades). Bajo el precio vigente de la sucursal requiere usuario y PIN de autorización de un administrador, distinto de su contraseña y con vencimiento (24 h por defecto) para obligar a rotarlo; no se puede repetir el PIN anterior. No se permite subir el precio. Cada cambio queda en `AjustePrecio` (precio anterior y nuevo, cajero, autorizador, motivo).

## D-022 · 2026-12-09 · Pago real registrado: Transbank externo y efectivo con vuelto
- **Decisión:** se elimina el resultado simulado. Con tarjeta, el pago se aprueba en la máquina Smart POS de Transbank y el cajero ingresa el código de transacción del voucher (obligatorio y único); tipo de tarjeta y cuotas son opcionales. En efectivo se registra el monto recibido y el vuelto. El botón PAGAR deja la venta pagada y descuenta el stock.

## D-023 · 2026-12-09 · Boleta electrónica con Blueline y registro en Softland
- **Decisión:** "Generar boleta" solicita folio y luego genera el TED en Blueline; se guarda folio, URL del PDF y TED. Neto = round(total/1,19), IVA = total − neto (igual al caso real 19.000 → 15.966 + 3.034); el neto se reparte por línea. Tras la boleta se envía la venta a la API de Softland (Bearer token) con los mismos montos; los códigos de bodega, vendedor y auxiliar se configuran por sucursal. Ambas integraciones son asíncronas: si fallan quedan en cola con reintentos (la venta no se bloquea) y el folio se reutiliza para no perder folios. URLs, token y datos del emisor solo en `.env`; sin ellos funcionan en modo simulado.
- **Pendiente de validar con pruebas reales:** precio unitario neto con decimales cuando la cantidad es mayor a 1; impresión térmica del PDF417 y envío por email.

## D-024 · 2026-12-09 · Semáforo de conexiones
- **Decisión:** `/estado/conexiones` informa internet, Blueline y Softland mediante verificación TCP con caché (no consume las APIs ni folios). Transbank se muestra como externo.

## D-025 · 2026-12-09 · Catálogo maestro, carga Excel, copia de eventos e informe
- **Decisión:** el administrador gestiona productos (SKU = código Softland, código de barras separado, categoría, imagen guardada en el servidor) e importa el maestro desde Excel. La carga de stock y precios por sucursal se hace con Excel/CSV (SKU, Nombre Producto, Cantidad, Precio Normal, Precio Evento) en dos pasos: previsualización con errores y avisos, y confirmación todo-o-nada con documento de referencia (guía de despacho). Una sucursal nueva puede copiar surtido, precios, cajas y parámetros de otra (el stock parte en cero). El informe del evento muestra ventas, descuentos, stock final, movimientos, observaciones e integraciones, y se exporta a Excel con una hoja "Reingreso bodega".
- **Fuera de alcance por ahora:** reingreso automático a bodega con autorización (módulo opcional futuro), cross-sell/up-sell. (La anulación con nota de crédito se incorporó en D-033.)

## D-026 · 2026-12-09 · Interfaz de operación conectada y prototipo como demostración
- **Decisión:** la interfaz detecta si hay servidor POS (`/health`). Con servidor muestra la caja en `/` y la administración en `/admin` (ingreso, sucursales y cajas, surtido y stock con carga Excel, productos, usuarios, ventas, integraciones e informe con exportación). Sin servidor (Vercel) muestra el prototipo de demostración. El servidor devuelve la interfaz para rutas como `/admin/...`.
- **Caja:** PIN con teclado numérico, selección de sucursal y caja (recuerda la última del equipo), inicio de caja opcional, lector de código de barras siempre enfocado (en pantallas táctiles no se enfoca solo; ver D-029), descuento con autorización, cobro con tarjeta (código del voucher) o efectivo con vuelto, boleta con impresión térmica de 80 mm (timbre PDF417) y semáforo de conexiones. La venta en curso se recupera si se recarga la página.
- **Pendiente de validar en terreno:** formato de impresión en la impresora térmica real y lectura del timbre PDF417.
- **Documentos a ajustar:** capturas y descripción de la puesta en marcha (nuevas evidencias en `evidencia/mvp/`).

## D-027 · 2026-12-12 · Autorización rechazada responde 403, no 401
- **Decisión:** cuando falla la autorización de un tercero (usuario o PIN de administrador incorrecto, PIN vencido o bloqueo por intentos al autorizar un descuento) la API responde **403** (`AutorizacionRechazada`). El **401** queda reservado para la sesión de quien hace la petición (token ausente, inválido o vencido, y login fallido).
- **Motivo:** la interfaz interpreta todo 401 como sesión expirada y cierra la sesión. Con 401, un PIN de administrador mal escrito expulsaba al cajero de su caja (PR #2).

## D-028 · 2026-12-12 · Ambiente staging en Railway desde la rama `staging`
- **Decisión:** la demo en Railway (plan Hobby) se despliega desde la rama `staging`, no desde `main`. Se publica con `git push origin main:staging` solo cuando una persona lo pide. Datos de demostración en el volumen `/data`, integraciones simuladas y PIN de cajeros de demostración se mantienen para que los usuarios de prueba hagan sus pruebas. Detalle en `docs/DESPLIEGUE_RAILWAY.md`.
- **Motivo:** `main` puede recibir cambios sin publicarlos de inmediato a quienes están probando.

## D-029 · 2026-12-15 · Caja adaptada a móvil
- **Decisión:** bajo 1024 px la pantalla de venta usa un encabezado compacto (botones con ícono y semáforo con puntos). El catálogo ocupa todo el alto con scroll y las categorías se desplazan horizontalmente. El carrito pasa a una barra inferior con unidades y total, que abre la venta en un panel a pantalla completa. Sobre 1024 px el diseño no cambia.
- **Stock en las tarjetas:** bajo 640 px se muestra solo la cantidad, sin «Disponible» ni «Pocas». El color indica el estado: verde disponible, ámbar pocas unidades (según `umbral_pocas_unidades`) y rojo sin stock. El texto completo queda en el lector de pantalla.
- **Lector en pantallas táctiles:** no se enfoca automáticamente, porque abriría el teclado en cada acción. El cajero toca el campo para escanear.
- **Motivo:** en la demo de Railway vista en un teléfono, catálogo y carrito se repartían el alto y no se veía ningún producto. Evidencias: `evidencia/mvp/50-movil-catalogo.png`, `51-movil-venta.png` y `52-movil-pago.png`.

## D-030 · 2026-12-15 · Lectura de códigos de barras con la cámara del teléfono
- **Decisión:** en pantallas táctiles, junto al campo del lector aparece un botón de cámara. Abre la cámara trasera en pantalla completa y cada código leído se agrega a la venta, con vibración y el nombre del producto en pantalla. La cámara sigue abierta hasta tocar «Listo».
- **Lector:** se usa el lector nativo del navegador cuando existe (Chrome en Android). Si no existe (Safari en iPhone), se usa un lector WebAssembly (`barcode-detector`/ZXing) incluido en la aplicación, de unos 420 kB comprimidos, que se descarga solo al abrir la cámara y funciona sin internet. Formatos: EAN-13, EAN-8, UPC-A, UPC-E, Code 128, Code 39 e ITF.
- **Unidades:** mantener el producto frente a la cámara no suma unidades. Un código se vuelve a agregar solo después de haber estado 1,5 s fuera de la vista.
- **Restricción:** los navegadores solo permiten la cámara con HTTPS (o `localhost`). Funciona en Railway. En el servidor local por `http://IP:8000` la cámara no está disponible y el botón lo explica. Para eventos se mantiene el lector USB o Bluetooth, o habría que servir la caja por HTTPS en la red local (pendiente).

## D-031 · 2026-12-22 · Instalación limpia, migraciones y respaldos
- **Decisión:** el esquema se administra con **Alembic** (`backend/migrations/`) y se aplica solo al iniciar el servidor o con `python -m app migrar`. Una base creada antes de las migraciones se reconoce, se marca como revisión `0001` y se actualiza sin perder datos (caso del volumen de Railway).
- **Instalación:** `instalar.sh` / `instalar.ps1` compilan la interfaz, instalan dependencias y ejecutan `python -m app init`, que copia `.env.example` a `.env` si falta y crea el primer administrador. Ya no se cargan datos de demostración por defecto (`POS_SEED_ON_STARTUP=false`). La demo se obtiene con `python -m app init --demo` o con la variable en `true`.
- **Respaldo:** `python -m app respaldo` genera un .zip con una copia consistente de la base (API de respaldo de SQLite) y las imágenes, sin detener el servidor.
- **Motivo:** dejar una instalación reproducible para cualquier cliente y poder cambiar el modelo sin borrar datos reales.

## D-032 · 2026-12-22 · Boleta en PDF, envío por email y estado por paso
- **Decisión:** el flujo posterior al pago tiene tres pasos con estado propio: boleta (Blueline), registro en Softland y email al cliente (nuevo, tabla `envios_email`). Softland y email dependen solo de la boleta emitida; uno no espera al otro.
- **Reintentos:** se puede reintentar un paso o el flujo completo, desde la caja (ventas de su caja) o desde `/admin`. Es idempotente: un paso completado no se repite, la boleta reutiliza el folio ya asignado y la cola sigue reintentando lo pendiente. Al iniciar el servidor se liberan pasos que quedaron tomados.
- **Email:** lo envía el POS por SMTP (`POS_SMTP_*`) con la boleta en PDF adjunta. Sin servidor configurado queda simulado. El email puede agregarse o corregirse después de emitir y se reenvía.
- **Impresión:** la impresora térmica se simula con un PDF de 80 mm generado en el servidor (`fpdf2`, timbre con `pdf417gen`). Reemplaza la impresión HTML del navegador, que se retira junto con la dependencia `bwip-js`.
- **Riesgo conocido:** la API de Softland no recibe clave de idempotencia; si se pierde la respuesta de un envío exitoso, reintentar podría duplicar el registro.

## D-033 · 2026-12-22 · Anulación por el total con nota de crédito
- **Decisión:** el administrador anula una venta pagada siempre **por el total**, con motivo y **su PIN de autorización vigente**. Si la venta tiene boleta emitida, debe indicar el **folio de la nota de crédito** emitida en el sistema tributario (único por venta). Sin boleta emitida no corresponde nota de crédito.
- **Stock:** se indica si los productos vuelven al stock. Siempre se registra el movimiento `anulacion_venta` que revierte la venta; si no vuelven, se agrega un `decremento` con motivo **pérdida** y la referencia a la NC. El informe no los cuenta como vendidos y los muestra como decremento.
- **Historial:** la venta guarda fecha, administrador, motivo, folio de NC y si se devolvió el stock. Los envíos a Softland y emails que no alcanzaron a salir se cancelan; un folio asignado sin emitir queda como `anulado` y no se reintenta. Si la venta ya estaba en Softland se avisa que la NC debe registrarse allá.
- **Fuera de alcance:** emitir la nota de crédito automáticamente en Blueline (DTE 61) y enviarla a Softland. Quedan en `docs/MEJORAS_FUTURAS.md`.

## D-034 · 2026-12-22 · Formato del informe en Excel
- **Decisión:** el Excel exportado tiene título y fecha de generación, encabezados destacados, paneles fijos, filtros y orientación horizontal ajustada al ancho. Montos en formato CLP (`$#,##0`), cantidades con separador de miles, folios sin separador, fechas como fecha de Excel (hora de Chile) y SKU y códigos de barras como texto, para que no se conviertan a notación científica.
- **Totales:** las hojas de productos, reingreso, ventas, detalle y anulaciones tienen fila de total con `SUBTOTAL`, que respeta los filtros aplicados.
- **Contenido nuevo:** hoja **Anulaciones** (folio de boleta y de nota de crédito, stock devuelto o pérdida, motivo y administrador); en Ventas, el estado de Softland y del email; en Resumen, ventas anuladas, total anulado y emails por estado.

## D-035 · 2026-12-28 · Registro en Softland con API-Bridges-Write
- **Decisión:** el paso Softland envía una **boleta simple** a API-Bridges-Write (`POST /api/v1/write/{base}/boletas-simples`, contrato del PR #22 de `axes/API-Bridges`, commit `c44bb0f`). URL base, base (`prueba` por defecto o `devir`), token `abw_…` y códigos de bodega, vendedor y auxiliar son configuración; nada queda fijo en el código.
- **Cuerpo:** exactamente los campos del contrato. `fecha` = fecha de emisión de la boleta (AAAA-MM-DD); `oc_numero` = correlativo de la venta en el POS como texto; `precio_unitario` neto con hasta 4 decimales; sin `usuario` (lo pone el servicio desde el token). Se reemplaza el formato anterior (fecha con hora, `oc_numero` fijo, precio entero y `usuario`).
- **Validación local:** antes de enviar se aplican las reglas del servicio (largos, espacios, fecha de hasta 60 días, 1 a 40 líneas, cuadratura). La cuadratura de líneas es la del servicio: suma de cada línea redondeada a peso, con tolerancia de 1 peso. Una venta que no cumple, por ejemplo con más de 40 productos distintos, no se envía y queda en error para registrarla a mano.
- **Respuestas:** 201 guarda `nro_int`. 409 `BOLETA_FOLIO_EXISTE` no se trata como registro nuevo: queda en estado **revisar**, sin reintentos, y al anular se avisa que se verifique en Softland. 503 y fallas de red se reintentan con el mismo cuerpo. 401, 403, 413 y 422 no se reintentan solos (columna `reintentable`, migración `0004`).
- **Privacidad:** el token y el email del cliente no se escriben en logs ni en los mensajes de error guardados.
- **Acceso pendiente:** el POS corre en un laptop con IP distinta en cada evento y el servicio escucha solo en `127.0.0.1:8010` del servidor; la forma de acceso no está definida, así que `POS_SOFTLAND_WRITE_URL` queda vacía (modo simulado: no se registra nada en Softland).
- **Reemplaza** el riesgo conocido de D-032: el servicio no inserta dos veces un mismo folio.
