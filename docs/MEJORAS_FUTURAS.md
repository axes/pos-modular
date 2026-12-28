# Tareas pendientes y mejoras futuras

Trabajo fuera del alcance del MVP actual, para versiones siguientes. Nada de esta lista está implementado.
Última revisión: 22-12-2026.

## Prioridades sugeridas

1. **Validar las integraciones con los endpoints de prueba reales** de Blueline y Softland, y con un servidor SMTP real:
   folio y timbre, montos con decimales cuando la cantidad es mayor a 1, legibilidad del timbre PDF417 en el PDF y
   recepción del email. Hoy todo está probado contra servidores simulados; sin esta validación el POS no debería usarse
   en un evento real.
2. **Definir cómo llega el laptop del evento a API-Bridges-Write y probar contra la base PRUEBA.** El laptop cambia de
   IP en cada evento (router móvil) y el servicio escucha solo en `127.0.0.1:8010` del servidor `192.168.100.85`.
   Mientras no se defina, el paso Softland queda simulado y no registra nada. El contrato ya está implementado y
   validado con un servidor simulado; el folio repetido no duplica (el servicio responde 409).
3. **Respaldo programado y copia fuera del PC servidor:** hoy el respaldo es manual (`python -m app respaldo`). Si el PC
   del evento falla, se pierden las ventas y su historial. Programar un respaldo periódico y copiarlo a otro equipo o a la
   nube.

## Bloqueado por dependencias externas

- **Pago integrado con Transbank Smart POS:** requiere el kit de desarrollo (SDK) del Smart POS, al que hoy no hay
  acceso. Mientras tanto el cajero cobra en la máquina e ingresa el código del voucher (D-022).

## Tributario e integraciones
- **Nota de crédito automática:** emitirla en Blueline (DTE 61, con referencia a la boleta) al anular, en vez de
  registrar el folio de una NC emitida por fuera.
- **Anulaciones en Softland:** enviar la nota de crédito al ERP (hoy se avisa que debe registrarse allá).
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
- **Datos del emisor y credenciales configurables desde `/admin`** (hoy en `backend/.env`), para adaptar el sistema a
  otro cliente sin editar archivos.
- **Base de datos central (PostgreSQL)** para varias tiendas o eventos simultáneos con un panel consolidado.
- **Roles adicionales** (supervisor de caja) y registro de accesos.
- **Informes comparativos** entre eventos.
- **Probar `instalar.ps1` en Windows y la imagen Docker** (no se pudieron probar en el entorno de desarrollo).
