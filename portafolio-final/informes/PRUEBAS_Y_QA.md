# Pruebas y control de calidad — POS Modular

## 1. Ejecución verificada

| Dato | Valor |
|---|---|
| Fecha de ejecución | 22-12-2026, 22:06 (hora de Chile, UTC−3) |
| Repositorio | github.com/axes/pos-modular |
| Rama y commit | `main` @ `2bec9f8` («Integrar en main los PRs #8 a #11 (#12)») |
| Entorno | Linux, aislado; base SQLite en memoria por prueba; sin conexión al staging ni a servicios reales |
| Herramientas | pytest 9.2.0 (con `fastapi.testclient` y `httpx.MockTransport`), ruff 0.17.6, Vite 8 (build) |
| Pruebas ejecutadas | **92** |
| Aprobadas | **92** |
| Fallidas | 0 |
| Omitidas | 0 |
| Versiones de Python | 3.10.20 (la que usa la CI) y 3.13.18: mismo resultado |
| Análisis estático | `ruff check .`: sin observaciones |
| Compilación de la interfaz | `npm run build`: sin errores |
| CI en GitHub Actions | Workflow «backend» (ruff + pytest, Python 3.10) exitoso en el commit `2bec9f8` |

Advertencias: 1 aviso de obsolescencia de una dependencia (`StarletteDeprecationWarning` sobre `httpx` en el cliente de
pruebas). No afecta los resultados. La captura PR-01 se tomó ocultando advertencias (`-W ignore::Warning`) para que sea
legible; la salida completa está en `evidencias/pruebas/pytest-py310-detalle.txt`.

Archivos de respaldo de esta ejecución:

- `evidencias/pruebas/PR-01_ejecucion_pytest_py310.png`: captura de la ejecución (commit, pytest y ruff).
- `evidencias/pruebas/PR-02_detalle_pruebas_pytest.png`: nombre y resultado de cada una de las 92 pruebas.
- `evidencias/pruebas/pytest-py310.xml` y `pytest-py313.xml`: reportes JUnit generados por pytest.
- `evidencias/pruebas/pytest-py310-detalle.txt`: salida textual completa.

## 2. Qué cubren las pruebas

| Archivo | Pruebas | Qué verifica |
|---|---:|---|
| `test_caja.py` | 24 | Inicio y cierre de caja, venta por código de barras y SKU, precio de evento, descuento con autorización, pago con tarjeta y efectivo, idempotencia del pago, última unidad entre dos cajas, boleta, hora de Chile |
| `test_admin.py` | 14 | Sucursales y copia de evento, productos, imágenes, importación, surtido y precios, ajustes de stock con motivo, venta sin stock observada, informe y exportación Excel (incluye formato) |
| `test_auth.py` | 10 | Login de admin y cajero, PIN de 4 dígitos, bloqueo por intentos, separación de perfiles, caja en uso, PIN de autorización con vigencia y rotación, usuario desactivado |
| `test_flujo_boleta.py` | 10 | Boleta → Softland → email; fallas por paso y reintentos sin repetir pasos; email agregado después; cola; PDF |
| `test_integraciones.py` | 8 | Cálculo de neto e IVA con casos reales, decodificación del timbre, reintento con el mismo folio, operación sin internet, no emitir dos veces |
| `test_anulacion.py` | 7 | PIN obligatorio, nota de crédito obligatoria con boleta y no repetida, stock devuelto o pérdida, cancelación de envíos pendientes |
| `test_instalacion.py` | 6 | Migraciones iguales al modelo, actualización de una base antigua sin pérdida, comando `init`, respaldo y restauración |
| `test_cargas.py` | 5 | Plantilla, previsualización con errores, confirmación, CSV con formatos chilenos |
| `test_productos.py` | 5 | Salud del servicio, catálogo, búsqueda, lector de códigos |
| `test_frontend.py` | 3 | El servidor publica la interfaz y la API en el mismo origen |

Las integraciones externas se prueban contra **servidores simulados** que imitan las respuestas de Blueline y Softland
(`httpx.MockTransport`) y un SMTP en memoria. Ninguna prueba usa credenciales ni servicios reales.

## 3. Verificación funcional en la interfaz (esta auditoría)

Se ejecutó una instancia local aislada del mismo commit (`python -m app init --demo`, base SQLite temporal) y se
recorrieron con un navegador automatizado (Playwright/Chromium) los flujos de EV-01 a EV-08: ingreso de cajeros,
selección de caja, venta, cobro con tarjeta y efectivo, boleta simulada con email simulado, vista móvil, administración,
stock, anulación con nota de crédito e informe Excel. No se registraron errores en la consola del navegador. Las capturas
están en `evidencias/funcionales/`.

Durante esta verificación se detectó la observación **O-1** (ver `ESTADO_MVP.md`): la fila de total de la hoja «Ventas»
del Excel incluye ventas abiertas y anuladas.

## 4. Validación manual preliminar

Tamara Villarroel realizó pruebas exploratorias de la aplicación como validación manual preliminar. No se registró una
matriz formal ni resultados cuantitativos de esas pruebas, por lo que no se presentan cifras. Sus observaciones
contribuyeron a los ajustes de interfaz realizados durante el desarrollo.

## 5. Incidencias corregidas durante el desarrollo (con respaldo en GitHub)

| # | Incidencia | Causa | Corrección | Respaldo |
|---|---|---|---|---|
| 1 | Al escribir mal el PIN del administrador para autorizar un descuento, **se cerraba la sesión del cajero**. | El servidor respondía 401 y la interfaz interpreta todo 401 como sesión expirada. | Nuevo error 403 «Autorización rechazada» para credenciales de un tercero; el login sigue respondiendo 401. Prueba de regresión que fallaba antes del arreglo. | PR #2, commit `7972c08`; decisión D-027 |
| 2 | En un teléfono, la pantalla de venta **no mostraba ningún producto**: catálogo y carrito se repartían el alto y el catálogo quedaba en cero. Se detectó al abrir el staging desde un móvil. | Diseño de dos columnas fijo pensado para escritorio. | Vista móvil: encabezado compacto, catálogo a pantalla completa y carrito en una barra inferior. | Commit `135f630`; decisión D-029; PRs #5 y #6 con ajustes posteriores |
| 3 | El backend **no iniciaba en el PC del equipo** (Python 3.10): error de importación de `datetime.UTC`. | Se habían usado funciones disponibles solo desde Python 3.11. | Código compatible con 3.10 y la CI fijada en Python 3.10 para detectarlo antes. | Commit `cec706e` |

Incidencia de proceso: los PRs #8 a #11 estaban encadenados y, al integrarse, cada uno quedó en la rama del anterior y no
en `main`. Se detectó al revisar el estado antes de la entrega y se corrigió con el PR #12, verificando que el contenido
resultante fuera idéntico al revisado.

## 6. Limitaciones de la validación

- No hay pruebas automatizadas de la interfaz (frontend); se verificó con recorridos en navegador automatizado.
- Las integraciones con Blueline, Softland y SMTP **no se han validado con sus endpoints reales**.
- No se ha probado una impresora térmica real ni la lectura del timbre PDF417 con un lector del SII.
- No hay pruebas de carga ni de concurrencia más allá de dos cajas simultáneas.
- No se ha realizado un piloto en un evento real ni una prueba en red local con varios equipos físicos.
- `instalar.ps1` (Windows) y la imagen Docker no se ejecutaron en este entorno.
- No hay medición de cobertura de código.
