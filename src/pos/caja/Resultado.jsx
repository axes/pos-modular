import { useEffect, useState } from 'react'
import { CheckCircle2, FileText, Printer, RotateCw } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import { api, pesos } from '../api'
import { Alerta, Campo, Input } from '../ui'
import Ticket from './Ticket'

const ESTADO = {
  no_solicitado: ['neutral', 'Sin generar'],
  pendiente: ['warn', 'En cola'],
  folio_asignado: ['warn', 'Folio asignado, pendiente'],
  error: ['danger', 'Error, en cola'],
  emitido: ['success', 'Emitida'],
}

export function useEmisor() {
  const [emisor, setEmisor] = useState(null)
  useEffect(() => { api('caja', '/caja/emisor').then(setEmisor).catch(() => {}) }, [])
  return emisor
}

export function PanelBoleta({ venta, setVenta, toast, emisor }) {
  const [email, setEmail] = useState(venta.email_cliente || '')
  const [enviando, setEnviando] = useState(false)
  const d = venta.documento

  const generar = async () => {
    setEnviando(true)
    try {
      const doc = await api('caja', `/caja/ventas/${venta.id_venta}/boleta`, { method: 'POST', body: { email_cliente: email.trim() || null } })
      const v = { ...venta, documento: doc, email_cliente: email.trim() || venta.email_cliente }
      setVenta(v)
      if (doc.estado === 'emitido') {
        toast(`Boleta N° ${doc.folio} emitida${doc.simulado ? ' (simulada)' : ''}`)
        setTimeout(() => window.print(), 400)
      } else toast('No se pudo emitir ahora; la boleta quedó en cola y se enviará automáticamente.', 'aviso', 8000)
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setEnviando(false)
    }
  }

  if (!d) return null
  const [tono, texto] = ESTADO[d.estado] || ['neutral', d.estado]
  return (
    <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-bold">Boleta electrónica</h3>
        <Badge tone={tono}>{texto}{d.folio ? ` · N° ${d.folio}` : ''}</Badge>
      </div>
      {d.simulado && <Alerta tono="aviso">Modo simulado: Blueline no está configurado. Este documento no tiene validez tributaria.</Alerta>}
      {d.ultimo_error && d.estado !== 'emitido' && <Alerta tono="aviso">{d.ultimo_error}</Alerta>}
      {d.estado !== 'emitido' ? (
        <>
          <Campo label="Email del cliente (opcional)"><Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></Campo>
          <Button size="lg" className="w-full" icon={d.estado === 'no_solicitado' ? FileText : RotateCw} disabled={enviando} onClick={generar}>
            {enviando ? 'Generando…' : d.estado === 'no_solicitado' ? 'Generar boleta' : 'Reintentar boleta'}
          </Button>
        </>
      ) : (
        <div className="grid gap-2 sm:grid-cols-2">
          <Button icon={Printer} onClick={() => window.print()}>Imprimir boleta</Button>
          {d.url_pdf ? <a href={d.url_pdf} target="_blank" rel="noreferrer" className="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl border-2 border-navy-200 px-5 font-semibold text-navy-900 hover:bg-navy-50"><FileText className="size-5" /> Ver PDF</a>
            : <Button variant="outline" disabled>PDF no disponible</Button>}
        </div>
      )}
      {d.estado === 'emitido' && <Ticket venta={venta} emisor={emisor} />}
    </div>
  )
}

export default function Resultado({ venta: inicial, toast, onNueva }) {
  const [venta, setVenta] = useState(inicial)
  const emisor = useEmisor()
  return (
    <div className="min-h-full bg-slate-50 p-5">
      <div className="mx-auto max-w-xl space-y-4">
        <div className="text-center">
          <CheckCircle2 className="mx-auto size-20 text-green-600" strokeWidth={1.4} />
          <h1 className="text-3xl font-extrabold text-navy-900">Venta pagada</h1>
          <p className="text-slate-600">{venta.numero} · {pesos(venta.total)} · {venta.medio_pago === 'tarjeta' ? `Tarjeta ${venta.pago?.codigo_transaccion}` : 'Efectivo'}</p>
          {venta.pago?.vuelto > 0 && <p className="mt-2 text-2xl font-bold text-green-700">Vuelto: {pesos(venta.pago.vuelto)}</p>}
        </div>
        {venta.observacion && <Alerta tono="aviso">{venta.observacion}</Alerta>}
        <PanelBoleta venta={venta} setVenta={setVenta} toast={toast} emisor={emisor} />
        <Button variant="success" size="xl" className="w-full" onClick={onNueva}>Nueva venta</Button>
      </div>
    </div>
  )
}
