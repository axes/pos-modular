# Estado técnico del MVP — POS Modular

**Versión evaluada:** rama `main`, commit `2bec9f8` (22-12-2026).
**Fuentes:** código fuente, `docs/DECISIONES.md` (D-001 a D-034), historial de Git y PRs #1–#12, pruebas automatizadas
y verificación funcional en una instancia local aislada con datos de demostración (sin usar el staging compartido).

> POS Modular es un **MVP académico**. No es una solución comercial terminada: las integraciones tributarias y con el
> ERP están implementadas como adaptadores, pero solo se han probado contra servidores simulados.

## 1. Resumen

| Ámbito | Estado |
|---|---|
| Caja (venta, cobro, turno) | Implementado y verificado |
| Administración (sucursales, productos, stock, usuarios, ventas, informes) | Implementado y verificado |
| Boleta electrónica, Softland y email | Implementado; **simulado** en pruebas y en staging |
| Transbank Smart POS | **Pendiente** (bloqueado: requiere el kit del Smart POS) |
| Autoatención (tótem) | **Solo prototipo visual**, sin backend |
| Preparación para uso productivo | **Pendiente de validación** (ver sección 4) |

## 2. Matriz de estado

Leyenda: ✅ Implementado y verificado · 🟡 Implementado parcialmente o simulado · ⏳ Pendiente de desarrollo o validación.
"Verificado" significa cubierto por pruebas automatizadas **y** comprobado en la interfaz durante esta auditoría.

| Funcionalidad | Estado | Evidencia y observaciones |
|---|---|---|
| Ingreso del cajero con usuario y PIN, selección de sucursal y caja | ✅ | EV-01 · `test_auth.py` |
| Venta asistida: catálogo, búsqueda, categorías, «Solo con stock», cantidades | ✅ | EV-02 · `test_caja.py` |
| Lector de código de barras (teclado USB/Bluetooth) y por SKU | ✅ | `test_caja.py`, `test_productos.py` |
| Lector con la cámara del teléfono | 🟡 | Probado con cámara simulada en navegador; requiere HTTPS, no probado en un teléfono real |
| Vista móvil de la caja | ✅ | EV-02b |
| Cobro con tarjeta (registro del código del voucher) y en efectivo con vuelto | ✅ | EV-03 · `test_caja.py`. El pago con tarjeta se hace fuera del POS |
| Cambio de precio con autorización (PIN rotativo del administrador) | ✅ | `test_caja.py`, `test_auth.py` (vigencia y rotación) |
| Venta sin stock en sistema, con observación para revisar | ✅ | `test_admin.py`, `test_caja.py` |
| Turnos: apertura, ventas del turno, cierre con cuadratura opcional | ✅ | `test_caja.py` |
| Boleta en PDF de 80 mm con timbre (impresora simulada) | 🟡 | EV-04b · `test_flujo_boleta.py`. Impresora térmica real no probada; lectura del PDF417 no validada |
| Estado por paso (boleta → Softland → email) y reintento por paso o completo | ✅ | EV-04a, EV-05b · `test_flujo_boleta.py`, `test_integraciones.py` |
| Sucursales y eventos, copia de configuración, cajas | ✅ | EV-06b · `test_admin.py` |
| Catálogo de productos con imagen, categorías e importación | ✅ | EV-06a · `test_admin.py`, `test_productos.py` |
| Usuarios (cajeros con PIN, administradores) | ✅ | EV-06c · `test_auth.py` |
| Stock por sucursal, ajustes con motivo, historial de movimientos | ✅ | EV-07a, EV-07b · `test_admin.py` |
| Carga de stock y precios desde Excel (previsualizar y confirmar) | ✅ | EV-07c · `test_cargas.py` |
| Anulación por el total con PIN y nota de crédito; stock devuelto o pérdida | ✅ | EV-05c · `test_anulacion.py`. El folio de la NC se ingresa a mano |
| Informe del evento y exportación a Excel (9 hojas) | ✅ | EV-05a, EV-08 · `test_admin.py`. Ver observación O-1 |
| Instalación limpia, migraciones de base de datos y respaldo | ✅ | `test_instalacion.py`. `instalar.ps1` (Windows) no probado |

### Integraciones y aspectos solicitados

| Tema | Estado | Detalle verificable |
|---|---|---|
| **Transbank** | ⏳ | No hay integración. Se cobra en la máquina Smart POS y el cajero ingresa el código del voucher (D-022). La integración requiere el SDK del Smart POS, al que el equipo no tiene acceso. |
| **Blueline** (boleta electrónica, DTE 39) | 🟡 | Adaptador implementado (`backend/app/integraciones/blueline.py`): pide folio y timbre, guarda el folio antes del timbre para reintentar sin consumir otro. Probado contra un servidor HTTP simulado que imita sus respuestas. **No validado con el endpoint de pruebas real.** Sin URL configurada funciona en modo simulado (así está el staging). |
| **Softland ERP** | 🟡 | Adaptador implementado (`softland.py`): envía la venta a la API propia con token Bearer. Probado contra un servidor simulado. **No validado con el endpoint real.** No envía clave de idempotencia: un reintento tras una respuesta perdida podría duplicar el registro. |
| **Documentos tributarios electrónicos** | 🟡 | Boleta simulada con folio y timbre de demostración, marcada «SIMULACIÓN · SIN VALOR TRIBUTARIO». Nota de crédito: solo se registra el folio de una NC emitida fuera del POS; la emisión automática (DTE 61) está pendiente. |
| **Email al cliente** | 🟡 | Implementado por SMTP con la boleta en PDF adjunta. Probado con un servidor SMTP local (`aiosmtpd`). No probado con un proveedor real con TLS. |
| **Autoatención (tótem)** | ⏳ | Existe solo en el prototipo visual del Entregable II (Vercel), con datos ficticios. No está conectado al backend. |
| **Red local** | 🟡 | Diseñado para que un PC sea servidor y las demás cajas entren por su IP (D-008). Verificado localmente (servidor escuchando en 0.0.0.0, varias sesiones simultáneas). **No hay piloto en un evento real.** Sin HTTPS local, la cámara no está disponible. |
| **Seguridad y autenticación** | 🟡 | JWT por perfil; contraseñas y PIN con PBKDF2; bloqueo de 5 minutos tras 5 intentos fallidos; PIN de autorización con vencimiento (24 h por defecto); secretos fuera del repositorio (`.env`, `.gitignore`). Sin auditoría de seguridad externa; el bloqueo vive en memoria; en red local el tráfico va por HTTP. Las credenciales de demostración son públicas. |
| **Preparación para uso productivo** | ⏳ | Hay instalador, migraciones y respaldo manual. Faltan: validación con endpoints reales, clave de idempotencia en Softland, respaldo automático, prueba en un evento real y en Windows. |

## 3. Observaciones de la auditoría

- **O-1. Total de la hoja «Ventas» del Excel.** La fila de total suma todas las ventas listadas, incluidas las abiertas y
  las anuladas. En los datos de verificación mostró $470.750, mientras que el total vendido (solo ventas pagadas) es
  $370.800. La hoja tiene una nota que lo advierte y el total correcto está en la hoja «Resumen», pero puede confundir.
  No se corrigió porque esta tarea no modifica el código. Queda como mejora (filtrar por estado o sumar solo pagadas).
- **O-2. Conteo de pruebas.** Algunos PRs (#8 a #11) indican 87–94 pruebas. La ejecución verificada sobre `main` da
  **92 pruebas**. La cifra correcta para el portafolio es 92.
- **O-3. Rama de despliegue en Railway.** `docs/DECISIONES.md` (D-028) indica que el staging se despliega desde la rama
  `staging`, pero el 15-12-2026 se observó desplegando commits de `main`. Conviene confirmarlo en la configuración del
  servicio.

## 4. Riesgos y pendientes principales

1. Validar Blueline, Softland y el email con sus endpoints de prueba reales (folio, timbre, montos con decimales,
   lectura del PDF417). Es requisito para cualquier uso real.
2. Clave de idempotencia en la API de Softland, para evitar ventas duplicadas en el ERP.
3. Respaldo programado y copia fuera del PC servidor.
4. Integración con Transbank (bloqueada por el SDK), nota de crédito automática, HTTPS en red local, tótem.

El detalle está en `docs/MEJORAS_FUTURAS.md` del repositorio.

## 5. Cambios respecto del prototipo original

| Prototipo (Entregable II, 01-12-2026) | MVP (22-12-2026) |
|---|---|
| Solo interfaz (React), sin backend; datos ficticios en el navegador | Backend FastAPI con base de datos SQLite y migraciones |
| Login simulado (elegir perfil) | Login real: cajero con PIN, administrador con contraseña, sesiones JWT |
| «Caja» como pantalla única | Sucursal (evento o tienda) → caja → turno por cajero |
| Pago aprobado/rechazado con un botón | Registro del voucher de la máquina o efectivo con vuelto; stock descontado al pagar |
| Boleta y ERP como etiquetas «Integración futura» | Flujo boleta → Softland → email con estado y reintentos (simulado sin credenciales) |
| Panel administrativo con indicadores ficticios | Administración completa e informe exportable a Excel |
| Tótem de autoatención | Se mantiene solo en el prototipo; queda como mejora futura |
| Despliegue en Vercel | Vercel (prototipo) + Railway (MVP) + instalación en red local |

Los ajustes respondieron a la operación real de ventas en eventos del caso de referencia (D-011 a D-025), sin cambiar el
objetivo del proyecto.
