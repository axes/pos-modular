# Índice de evidencias — POS Modular

**Versión de todas las evidencias:** `main` @ `2bec9f8` · **Fecha:** 22-12-2026.

**Origen de las capturas funcionales:** instancia local aislada del commit evaluado, iniciada con
`python -m app init --demo` (datos de demostración, base SQLite temporal) y recorrida con un navegador automatizado. Son
pantallas reales de la aplicación, no imágenes generadas. No se usó el staging compartido ni credenciales reales. Todas
las boletas, envíos a Softland y emails que aparecen están **simulados** y así lo indica la propia aplicación.

Estado de verificación: **Verificado** = la pantalla se reprodujo en esta auditoría y la función está cubierta por
pruebas automatizadas. **Simulado** = la función opera, pero la integración externa no es real.

| ID | Archivo | Descripción | Funcionalidad o competencia | Estado | Apartado sugerido |
|---|---|---|---|---|---|
| EV-01a | `evidencias/funcionales/EV-01a_acceso_cajero_pin.png` | Ingreso del cajero con usuario y teclado de PIN | Autenticación por perfil | Verificado | Producto tecnológico |
| EV-01b | `evidencias/funcionales/EV-01b_seleccion_sucursal_y_caja.png` | Elección de sucursal y caja; la Caja 2 aparece en uso por otro cajero | Concurrencia de cajas, sucursales | Verificado | Producto tecnológico |
| EV-02 | `evidencias/funcionales/EV-02_pos_asistido_con_productos.png` | POS asistido con 3 productos (uno con precio de evento) y total | Caja, precios por sucursal | Verificado | Producto tecnológico · Validación |
| EV-02b | `evidencias/funcionales/EV-02b_pos_movil.png` | Caja en un teléfono (390 px): catálogo y barra de venta | Diseño adaptable | Verificado | Producto tecnológico · Construir-Medir-Aprender |
| EV-03a | `evidencias/funcionales/EV-03a_cobro_tarjeta_demostracion.png` | Cobro con tarjeta: el código del voucher se ingresa a mano (sin integración Transbank) | Flujo de pago | Verificado (pago externo) | Pruebas y resultados |
| EV-03b | `evidencias/funcionales/EV-03b_cobro_efectivo_con_vuelto.png` | Cobro en efectivo con montos sugeridos y vuelto calculado | Reglas de negocio en el servidor | Verificado | Pruebas y resultados |
| EV-04a | `evidencias/funcionales/EV-04a_resultado_venta_documento_simulado.png` | Venta pagada; boleta, Softland y email con estado por paso, marcados «simulado» | Integraciones, reintentos | Simulado | Evidencia tributaria · Pruebas |
| EV-04b | `evidencias/funcionales/EV-04b_boleta_pdf_simulada.png` | PDF de 80 mm de la boleta, con la leyenda «SIMULACIÓN» y «SIN VALOR TRIBUTARIO» y timbre de demostración | Documento tributario simulado | Simulado | Evidencia tributaria |
| EV-05a | `evidencias/funcionales/EV-05a_panel_administracion_informe.png` | Informe del evento: totales, medios de pago, cajeros, cajas, integraciones y productos | Panel de administración | Verificado | Impacto y evaluación |
| EV-05b | `evidencias/funcionales/EV-05b_ventas_e_integraciones.png` | Ventas con filtros y estado B·S·E (boleta, Softland, email) por venta | Trazabilidad | Verificado | Producto tecnológico |
| EV-05c | `evidencias/funcionales/EV-05c_detalle_venta_anulada_nota_credito.png` | Venta anulada con nota de crédito N° 5501, stock registrado como pérdida y responsable | Anulación auditada | Verificado (NC ingresada a mano) | Producto tecnológico |
| EV-06a | `evidencias/funcionales/EV-06a_gestion_productos.png` | Catálogo de productos con SKU, código de barras, categoría y precio | Gestión de productos | Verificado | Producto tecnológico |
| EV-06b | `evidencias/funcionales/EV-06b_sucursales_y_cajas.png` | Sucursales: tienda y un evento creado copiando la configuración de otra | Sucursales y eventos | Verificado | Producto tecnológico |
| EV-06c | `evidencias/funcionales/EV-06c_usuarios.png` | Usuarios administradores y cajeros | Gestión de usuarios | Verificado | Producto tecnológico |
| EV-07a | `evidencias/funcionales/EV-07a_surtido_stock_y_precios.png` | Surtido de la sucursal con stock, precio normal y precio de evento | Inventario por sucursal | Verificado | Producto tecnológico |
| EV-07b | `evidencias/funcionales/EV-07b_movimientos_de_stock.png` | Historial: ventas, merma con motivo, anulación y pérdida con referencia a la NC | Inventario auditable | Verificado | Producto tecnológico |
| EV-07c | `evidencias/funcionales/EV-07c_carga_excel_stock.png` | Carga de stock y precios desde Excel (plantilla, previsualización) | Carga masiva | Verificado | Producto tecnológico |
| EV-08a | `evidencias/funcionales/EV-08a_informe_excel_resumen_y_productos.png` | Excel exportado desde `/admin`, abierto en LibreOffice: hojas Resumen y Productos | Informes | Verificado | Evidencia del MVP |
| EV-08b | `evidencias/funcionales/EV-08b_informe_excel_ventas_y_anulaciones.png` | Hojas Ventas y Anulaciones (ver observación O-1 sobre el total de Ventas) | Informes | Verificado, con observación | Evidencia del MVP |
| EV-08c | `evidencias/funcionales/EV-08c_informe_excel_reingreso_bodega.png` | Hoja Reingreso bodega: stock final para la guía de logística | Informes | Verificado | Evidencia del MVP |
| EV-09 | `evidencias/tecnicas/EV-09_arquitectura_modular.png` y `.svg` (copia en `diagramas/`) | Arquitectura real: terminales, capas del servidor, datos, integraciones y ambientes | Arquitectura de software | Verificado contra el código | Oportunidades de proyección · Competencias |
| EV-10a | `evidencias/tecnicas/EV-10a_historial_git.png` | Salida real de `git log` de `main` (21 commits, 01 al 22-12-2026) | Control de versiones | Verificado | Metodología · Evolución |
| EV-10b | `evidencias/tecnicas/EV-10b_pull_requests.png` | Los 12 pull requests con rama de origen, destino y fecha | Flujo de trabajo con PRs | Verificado | Metodología · Uso de IA |
| EV-10c | `evidencias/tecnicas/EV-10c_organizacion_codigo.png` | Estructura de carpetas, servicios, pruebas, migraciones y conteo de líneas | Organización del código | Verificado | Competencias técnicas |
| PR-01 | `evidencias/pruebas/PR-01_ejecucion_pytest_py310.png` | Ejecución real: commit, 92 pruebas aprobadas y ruff sin observaciones | Pruebas automatizadas | Verificado | Pruebas y resultados |
| PR-02 | `evidencias/pruebas/PR-02_detalle_pruebas_pytest.png` | Nombre y resultado de las 92 pruebas | Pruebas automatizadas | Verificado | Pruebas y resultados (anexo) |
| PR-03 | `evidencias/pruebas/pytest-py310.xml`, `pytest-py313.xml`, `pytest-py310-detalle.txt` | Reportes JUnit y salida completa de pytest | Trazabilidad de pruebas | Verificado | Anexo |
| DG-01 | `diagramas/modalidades_despliegue.png` | Diagrama complementario de módulos y modalidades de despliegue (elaborado el 15-12-2026) | Arquitectura y proyección | Referencial | Oportunidades de proyección |

## Informes del paquete

| Archivo | Contenido |
|---|---|
| `informes/ESTADO_MVP.md` | Matriz de estado (verificado, simulado, pendiente), observaciones de la auditoría y cambios respecto del prototipo |
| `informes/PRUEBAS_Y_QA.md` | Ejecución de pruebas, cobertura por archivo, incidencias corregidas y limitaciones |
| `informes/EVOLUCION_PROYECTO.md` | Línea de tiempo, uso de agentes IA y herramientas de innovación |
| `video/GUION_DEMOSTRACION.md` | Guion y secuencia de grabación (90–120 s) |

Evidencias anteriores del repositorio (no modificadas): `evidencia/` (prototipo, 01-12-2026) y `evidencia/mvp/`.
