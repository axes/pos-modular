# Mejoras futuras

Ideas fuera del alcance del MVP actual, para versiones siguientes. No están implementadas.

## Tributario e integraciones
- **Nota de crédito automática:** emitirla en Blueline (DTE 61, con referencia a la boleta) al anular, en vez de
  registrar el folio de una NC emitida por fuera.
- **Anulaciones en Softland:** enviar la nota de crédito al ERP (hoy se avisa que debe registrarse allá).
- **Idempotencia en Softland:** enviar una clave única por venta para que un reintento no duplique el registro.
- **Validación con endpoints de prueba reales** de Blueline y Softland, y de la lectura del timbre PDF417.
- **Pago integrado con Transbank** (POS integrado), en vez de ingresar el código del voucher a mano.
- **Devoluciones y anulaciones parciales** (hoy la anulación es por el total).
- **Alertas** al administrador cuando una integración acumula errores.

## Operación
- **HTTPS en la red local** (certificado propio o proxy), para usar la cámara como lector y la app instalable (PWA).
- **Terminales sin conexión al servidor:** vender en el navegador y sincronizar al reconectar.
- **Impresora térmica real** (ESC/POS) además del PDF de 80 mm.
- **Tótem de autoatención** conectado al backend (hoy solo en el prototipo).
- **Varias personas por caja** o cambio de cajero sin cerrar el turno.
- **Kit del evento definido por el Excel:** ocultar del surtido los productos que no vienen en la carga.

## Inventario y logística
- **Reingreso automático a bodega** con autorización, como módulo configurable.
- **Transferencias de stock** entre sucursales o eventos.
- **Cross-sell y up-sell** en la caja (sugerencias de productos relacionados).

## Instalación y administración
- **Paquete de instalación con la interfaz ya compilada** (sin Node.js) e inicio automático como servicio.
- **Respaldo programado** (diario) y copia automática fuera del PC servidor.
- **Datos del emisor y credenciales configurables desde `/admin`** (hoy en `backend/.env`), para adaptar el sistema a
  otro cliente sin editar archivos.
- **Base de datos central (PostgreSQL)** para varias tiendas o eventos simultáneos con un panel consolidado.
- **Roles adicionales** (supervisor de caja) y registro de accesos.
- **Informes comparativos** entre eventos.
