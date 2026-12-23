# Guion del video demostrativo — POS Modular (90–120 s)

**Formato:** grabación de pantalla con voz en off. **Resolución sugerida:** 1920×1080.
**Ambiente para grabar:** instancia local con datos de demostración (`python -m app init --demo`) o el staging, **con
autorización del equipo** si se registran ventas allí. No mostrar contraseñas: ingresar la del administrador fuera de
cámara o con el campo ya completo.

| # | Tiempo | Pantalla | Voz en off |
|---|---|---|---|
| 1 | 0:00–0:12 | Título «POS Modular · Ventas simples, gestión inteligente» | En ferias y eventos, vender rápido no basta: hay que controlar el stock de cada evento, emitir la boleta y cuadrar todo al final. Hoy eso se hace con herramientas que no están pensadas para ese escenario. |
| 2 | 0:12–0:22 | Diagrama EV-09 | POS Modular es un punto de venta modular. Un solo servidor atiende las cajas por navegador, incluso sin internet, en una red local. |
| 3 | 0:22–0:50 | Caja: PIN → sucursal y caja → agregar 3 productos → Cobrar → efectivo con vuelto → Pagar | El cajero entra con su PIN, elige su caja y vende desde el catálogo o con el lector de códigos. El cobro puede ser en efectivo, con vuelto calculado, o con tarjeta, registrando el código del voucher de la máquina. |
| 4 | 0:50–1:02 | Generar boleta → pasos Boleta, Softland y Email | Después del pago se genera la boleta, se registra la venta en el ERP y se envía por email. En esta demostración esas integraciones están simuladas; si una falla, se reintenta sola o con un botón. |
| 5 | 1:02–1:22 | `/admin`: informe del evento → movimientos de stock → exportar Excel | En administración se gestionan sucursales, productos y stock, con un historial de cada movimiento. Al cerrar el evento, el informe se exporta a Excel, incluida la hoja de reingreso a bodega. |
| 6 | 1:22–1:35 | Ejecución de pytest (PR-01) y GitHub (EV-10b) | Lo construimos por incrementos, con Git, pull requests y 92 pruebas automatizadas, apoyados por agentes de IA bajo nuestra supervisión. |
| 7 | 1:35–1:50 | `ESTADO_MVP.md` (tabla de integraciones) | Es un MVP académico: falta validar la boleta y el ERP con sus servicios reales, y la integración con Transbank requiere su kit de desarrollo. |
| 8 | 1:50–2:00 | Título final con enlace al repositorio | La base es abierta, para que otros negocios la adapten, con servicios de implementación y soporte como modelo comercial. |

## Secuencia de grabación

1. Preparar la instancia con datos de demostración y abrir la caja y `/admin` en pestañas separadas, con sesión iniciada.
2. Grabar cada escena por separado (permite repetir sin rehacer todo).
3. Para la escena 3, dejar el catálogo arriba y usar productos con stock.
4. Para la escena 5, tener ventas registradas antes de grabar (el informe no debe aparecer vacío).
5. Grabar la voz en off aparte y montar; mostrar en pantalla la leyenda «Integraciones simuladas» durante la escena 4.
6. Revisar que no aparezcan contraseñas, tokens ni datos personales reales antes de publicar.
