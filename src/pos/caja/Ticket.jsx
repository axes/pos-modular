import { useEffect, useRef, useState } from 'react'
import { fechaHora, pesos } from '../api'

// Boleta para impresora térmica de 80 mm (se imprime con la impresora configurada en este equipo).
// El timbre electrónico (TED) se dibuja como código PDF417. Formato a validar con pruebas reales.
export function Timbre({ ted }) {
  const ref = useRef(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    if (!ted || !ref.current) return
    import('bwip-js/browser').then(({ default: bwipjs }) => {
      try {
        bwipjs.toCanvas(ref.current, { bcid: 'pdf417', text: ted, eclevel: 5, columns: 12, scale: 2, height: 2 })
      } catch {
        setError(true)
      }
    }).catch(() => setError(true))
  }, [ted])
  if (!ted) return null
  return error ? <p>[Timbre no disponible]</p> : <canvas ref={ref} style={{ width: '100%', imageRendering: 'pixelated' }} />
}

export default function Ticket({ venta, emisor }) {
  const d = venta.documento
  return (
    <div className="ticket-print" aria-hidden="true">
      <div style={{ textAlign: 'center' }}>
        <strong>{emisor?.razon_social}</strong><br />
        RUT {emisor?.rut}<br />
        {emisor?.giro}<br />
        {emisor?.direccion}{emisor?.comuna ? `, ${emisor.comuna}` : ''}<br />
        <div style={{ border: '1px solid #000', margin: '6px 0', padding: '4px' }}>
          <strong>BOLETA ELECTRÓNICA</strong><br />N° {d?.folio}
        </div>
        {d?.simulado && <div><strong>*** SIMULACIÓN · SIN VALOR TRIBUTARIO ***</strong></div>}
      </div>
      <div>Fecha: {fechaHora(venta.fecha_pago || venta.fecha_hora)}</div>
      <div>Venta: {venta.numero} · {venta.terminal}</div>
      <hr />
      {venta.detalles.map((x) => (
        <div key={x.id_producto} style={{ marginBottom: 4 }}>
          <div>{x.nombre}</div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>{x.cantidad} x {pesos(x.precio_unitario)}</span><span>{pesos(x.subtotal)}</span></div>
        </div>
      ))}
      <hr />
      {d?.neto !== null && d?.neto !== undefined && (
        <>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Neto</span><span>{pesos(d.neto)}</span></div>
          <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>IVA (19%)</span><span>{pesos(d.iva)}</span></div>
        </>
      )}
      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '1.2em' }}><strong>TOTAL</strong><strong>{pesos(venta.total)}</strong></div>
      <div>Pago: {venta.medio_pago}{venta.pago?.codigo_transaccion ? ` · ${venta.pago.codigo_transaccion}` : ''}</div>
      {venta.pago?.vuelto ? <div>Recibido {pesos(venta.pago.monto_recibido)} · Vuelto {pesos(venta.pago.vuelto)}</div> : null}
      <div style={{ marginTop: 8 }}><Timbre ted={d?.ted} /></div>
      <div style={{ textAlign: 'center', fontSize: '0.85em' }}>Timbre Electrónico SII<br />Verifique documento en sii.cl</div>
    </div>
  )
}
