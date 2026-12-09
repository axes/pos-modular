import { useState } from 'react'
import Modal from '../../components/Modal'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import { api, fechaHora, pesos } from '../api'
import { Spinner, Vacio, useCarga } from '../ui'
import { PanelBoleta, useEmisor } from './Resultado'

const TONO = { pagada: 'success', abierta: 'info', cancelada: 'neutral', anulada: 'danger' }

export default function VentasTurno({ toast, onCerrar }) {
  const { datos, cargando, recargar } = useCarga(() => api('caja', '/caja/ventas'))
  const [sel, setSel] = useState(null)
  const emisor = useEmisor()
  return (
    <Modal label="Ventas del turno" maxWidth="max-w-3xl">
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
        <h2 className="text-xl font-bold text-navy-900">{sel ? sel.numero : 'Ventas del turno'}</h2>
        <Button variant="ghost" onClick={sel ? () => { setSel(null); recargar() } : onCerrar}>{sel ? 'Volver' : 'Cerrar'}</Button>
      </div>
      <div className="p-6">
        {sel ? <PanelBoleta venta={sel} setVenta={setSel} toast={toast} emisor={emisor} />
          : cargando ? <div className="grid place-items-center py-10"><Spinner /></div>
            : !datos?.length ? <Vacio>Aún no hay ventas en este turno.</Vacio> : (
              <ul className="divide-y divide-slate-100">
                {datos.map((v) => (
                  <li key={v.id_venta} className="flex flex-wrap items-center justify-between gap-2 py-3">
                    <div>
                      <div className="font-semibold">{v.numero} · {pesos(v.total)}</div>
                      <div className="text-sm text-slate-500">{fechaHora(v.fecha_hora)} · {v.cantidad_items} ítem(s){v.medio_pago ? ` · ${v.medio_pago}` : ''}</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge tone={TONO[v.estado]}>{v.estado}</Badge>
                      {v.documento && <Badge tone={v.documento.estado === 'emitido' ? 'success' : 'warn'}>Boleta: {v.documento.estado.replace('_', ' ')}</Badge>}
                      {v.estado === 'pagada' && <Button variant="outline" onClick={() => setSel(v)}>Boleta</Button>}
                    </div>
                  </li>
                ))}
              </ul>
            )}
      </div>
    </Modal>
  )
}
