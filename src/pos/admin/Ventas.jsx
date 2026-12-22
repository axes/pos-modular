import { useState } from 'react'
import { Printer, RefreshCw } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import Modal from '../../components/Modal'
import { abrirPdf, api, fechaHora, pesos } from '../api'
import PasosIntegracion from '../Integraciones'
import { Alerta, Campo, Input, Select, Spinner, Textarea, useCarga } from '../ui'
import { SelectorSucursal, Tabla, Tarjeta, Titulo } from './comunes'

const TONO = { pagada: 'success', abierta: 'info', cancelada: 'neutral', anulada: 'danger' }
const PUNTO = { ok: 'bg-green-500', pendiente: 'bg-amber-400', en_proceso: 'bg-navy-400', error: 'bg-red-500' }

// Resumen compacto de boleta · Softland · email para la tabla de ventas.
function ResumenIntegraciones({ v }) {
  const i = v.integraciones
  if (!i || i.boleta.estado === 'no_aplica') return '—'
  return (
    <span className="inline-flex items-center gap-1.5" title={`Boleta: ${i.boleta.estado} · Softland: ${i.softland.estado} · Email: ${i.email.estado}`}>
      {[['B', i.boleta], ['S', i.softland], ['E', i.email]].map(([l, p]) => (
        <span key={l} className={`grid size-5 place-items-center rounded-full text-[10px] font-bold text-white ${PUNTO[p.estado] || 'bg-slate-300'}`}>{l}</span>
      ))}
      {i.boleta.folio && <span className="text-xs text-slate-500">N° {i.boleta.folio}</span>}
    </span>
  )
}

function Detalle({ id, onCerrar, toast, onCambio }) {
  const { datos: cargada, recargar } = useCarga(() => api('admin', `/admin/ventas/${id}`), [id])
  const [actual, setActual] = useState(null)
  const v = actual?.id_venta === id ? actual : cargada
  const alCambiar = (nv) => { setActual(nv); onCambio() }
  const [motivo, setMotivo] = useState('')
  const [nota, setNota] = useState('')
  const [error, setError] = useState(null)
  const accion = async (fn, ok) => {
    setError(null)
    try { await fn(); toast(ok); setActual(null); recargar(); onCambio() } catch (e) { setError(e.message) }
  }
  return (
    <Modal label="Detalle de venta" maxWidth="max-w-2xl">
      <div className="space-y-4 p-6">
        {!v ? <Spinner /> : (
          <>
            <div className="flex items-center justify-between">
              <h2 className="text-xl font-bold text-navy-900">{v.numero}</h2>
              <Badge tone={TONO[v.estado]}>{v.estado}</Badge>
            </div>
            <p className="text-sm text-slate-600">{fechaHora(v.fecha_hora)} · {v.terminal} · {v.cajero}</p>
            <Tabla columnas={[{ t: 'Producto' }, { t: 'Cant.', derecha: true }, { t: 'Vigente', derecha: true }, { t: 'Cobrado', derecha: true }, { t: 'Subtotal', derecha: true }]}
                   filas={v.detalles.map((d) => ({ key: d.id_producto, celdas: [<span key="n">{d.nombre}{d.sin_stock_sistema && <Badge tone="warn" className="ml-2">sin stock</Badge>}{d.autorizado && <Badge tone="info" className="ml-2">autorizado</Badge>}</span>,
                     d.cantidad, pesos(d.precio_lista), pesos(d.precio_unitario), pesos(d.subtotal)] }))} />
            <div className="flex justify-between font-bold"><span>Total{v.descuento ? ` (descuento ${pesos(v.descuento)})` : ''}</span><span>{pesos(v.total)}</span></div>
            {v.pago && <p className="text-sm">Pago: {v.pago.medio}{v.pago.codigo_transaccion ? ` · código ${v.pago.codigo_transaccion}` : ''}{v.pago.vuelto ? ` · vuelto ${pesos(v.pago.vuelto)}` : ''}</p>}
            {v.estado === 'pagada' && v.documento && (
              <div className="space-y-2 border-t border-slate-200 pt-4">
                <div className="flex items-center justify-between gap-2">
                  <h3 className="font-bold text-navy-900">Boleta e integraciones</h3>
                  {v.documento.estado === 'emitido' && (
                    <Button variant="outline" icon={Printer} onClick={() => abrirPdf('admin', `/admin/ventas/${id}/boleta.pdf`, `boleta-${v.documento.folio}.pdf`).catch((e) => toast(e.message, 'error'))}>PDF</Button>
                  )}
                </div>
                {v.documento.estado === 'no_solicitado' ? (
                  <Button variant="outline" icon={RefreshCw} onClick={() => accion(() => api('admin', `/admin/ventas/${id}/integraciones/reintentar`, { method: 'POST' }), 'Boleta generada')}>Generar boleta</Button>
                ) : <PasosIntegracion venta={v} area="admin" onVenta={alCambiar} toast={toast} />}
              </div>
            )}
            {v.motivo_anulacion && <Alerta tono="error">Anulada: {v.motivo_anulacion}</Alerta>}
            {v.observacion && (
              <div className="space-y-2 rounded-xl border border-amber-200 bg-amber-50 p-4">
                <p className="text-sm text-amber-900">{v.observacion}</p>
                {v.observacion_revisada ? <Badge tone="success">Revisada: {v.nota_revision}</Badge> : (
                  <div className="flex gap-2"><Input placeholder="Nota de revisión" value={nota} onChange={(e) => setNota(e.target.value)} />
                    <Button disabled={nota.length < 3} onClick={() => accion(() => api('admin', `/admin/ventas/${id}/observacion/revisar`, { method: 'POST', body: { nota } }), 'Observación revisada')}>Marcar revisada</Button></div>
                )}
              </div>
            )}
            {v.estado === 'pagada' && v.documento?.estado !== 'emitido' && (
              <div className="space-y-2 border-t border-slate-200 pt-4">
                <Campo label="Anular venta (repone stock)"><Textarea value={motivo} onChange={(e) => setMotivo(e.target.value)} placeholder="Motivo (mín. 5 caracteres)" /></Campo>
                <Button variant="danger" disabled={motivo.trim().length < 5} onClick={() => window.confirm('¿Anular esta venta?') && accion(() => api('admin', `/admin/ventas/${id}/anular`, { method: 'POST', body: { motivo } }), 'Venta anulada')}>Anular venta</Button>
              </div>
            )}
            <Alerta tono="error">{error}</Alerta>
            <Button variant="outline" className="w-full" onClick={onCerrar}>Cerrar</Button>
          </>
        )}
      </div>
    </Modal>
  )
}

function Integraciones({ toast }) {
  const { datos, recargar } = useCarga(() => api('admin', '/admin/integraciones/pendientes'), [])
  const procesar = async () => {
    try { const r = await api('admin', '/admin/integraciones/procesar', { method: 'POST' }); toast(`Procesados: ${r.boletas_procesadas} boletas, ${r.envios_erp_procesados} envíos a Softland, ${r.emails_procesados} emails`); recargar() } catch (e) { toast(e.message, 'error') }
  }
  const total = (datos?.boletas.length || 0) + (datos?.erp.length || 0) + (datos?.email?.length || 0)
  return (
    <Tarjeta titulo={`Integraciones pendientes (${total})`} accion={<Button variant="outline" icon={RefreshCw} onClick={procesar}>Procesar cola ahora</Button>}>
      {!total ? <p className="text-sm text-slate-500">Sin boletas, envíos a Softland ni emails pendientes.</p> : (
        <Tabla columnas={[{ t: 'Venta' }, { t: 'Tipo' }, { t: 'Estado' }, { t: 'Intentos', derecha: true }, { t: 'Último error' }]}
               filas={[...datos.boletas.map((b) => ({ key: `b${b.id_venta}`, celdas: [b.numero, `Boleta${b.folio ? ` N° ${b.folio}` : ''}`, b.estado, b.intentos, b.ultimo_error || '—'] })),
                 ...datos.erp.map((e) => ({ key: `e${e.id_venta}`, celdas: [e.numero, 'Softland', e.estado, e.intentos, e.ultimo_error || '—'] })),
                 ...(datos.email || []).map((e) => ({ key: `m${e.id_venta}`, celdas: [e.numero, `Email · ${e.destinatario}`, e.estado, e.intentos, e.ultimo_error || '—'] }))]} />
      )}
    </Tarjeta>
  )
}

export default function Ventas({ sucursal, setSucursal, sucursales, toast }) {
  const [filtro, setFiltro] = useState({ estado: '', desde: '', hasta: '', con_observacion: '' })
  const { datos, cargando, recargar } = useCarga(() => api('admin', '/admin/ventas', { query: { id_sucursal: sucursal, ...filtro } }), [sucursal, filtro])
  const [sel, setSel] = useState(null)
  const set = (k) => (e) => setFiltro({ ...filtro, [k]: e.target.value })
  return (
    <>
      <Titulo accion={<SelectorSucursal sucursal={sucursal} setSucursal={setSucursal} sucursales={sucursales} />}>Ventas e integraciones</Titulo>
      <div className="space-y-4">
        <Integraciones toast={toast} />
        <Tarjeta titulo="Ventas">
          <div className="mb-3 grid gap-3 sm:grid-cols-4">
            <Campo label="Estado"><Select value={filtro.estado} onChange={set('estado')}><option value="">Todos</option>{Object.keys(TONO).map((e) => <option key={e} value={e}>{e}</option>)}</Select></Campo>
            <Campo label="Desde"><Input type="date" value={filtro.desde} onChange={set('desde')} /></Campo>
            <Campo label="Hasta"><Input type="date" value={filtro.hasta} onChange={set('hasta')} /></Campo>
            <Campo label="Observaciones"><Select value={filtro.con_observacion} onChange={set('con_observacion')}><option value="">Todas</option><option value="true">Solo con observación</option></Select></Campo>
          </div>
          {cargando && !datos ? <Spinner /> : (
            <Tabla columnas={[{ t: 'N°' }, { t: 'Fecha' }, { t: 'Caja' }, { t: 'Cajero' }, { t: 'Estado' }, { t: 'Medio' }, { t: 'Total', derecha: true }, { t: 'Boleta · Softland · Email' }, { t: '' }]}
                   vacio="Sin ventas para el filtro."
                   filas={(datos || []).map((v) => ({ key: v.id_venta, celdas: [v.numero, fechaHora(v.fecha_hora), v.terminal, v.cajero,
                     <span key="e" className="flex gap-1"><Badge tone={TONO[v.estado]}>{v.estado}</Badge>{v.observacion && !v.observacion_revisada && <Badge tone="warn">obs.</Badge>}</span>,
                     v.medio_pago || '—', pesos(v.total), <ResumenIntegraciones key="i" v={v} />,
                     <Button key="d" variant="ghost" onClick={() => setSel(v.id_venta)}>Ver</Button>] }))} />
          )}
        </Tarjeta>
      </div>
      {sel && <Detalle id={sel} toast={toast} onCerrar={() => setSel(null)} onCambio={recargar} />}
    </>
  )
}
