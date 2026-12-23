import { useState } from 'react'
import { CheckCircle2, FileText, Printer } from 'lucide-react'
import Button from '../../components/Button'
import { abrirPdf, api, pesos } from '../api'
import { Alerta, Campo, Input } from '../ui'
import PasosIntegracion from '../Integraciones'

export function PanelBoleta({ venta, setVenta, toast }) {
  const [email, setEmail] = useState(venta.email_cliente || '')
  const [enviando, setEnviando] = useState(false)
  const d = venta.documento

  const generar = async () => {
    setEnviando(true)
    try {
      const doc = await api('caja', `/caja/ventas/${venta.id_venta}/boleta`, { method: 'POST', body: { email_cliente: email.trim() || null } })
      setVenta(await api('caja', `/caja/ventas/${venta.id_venta}`))
      if (doc.estado === 'emitido') toast(`Boleta N° ${doc.folio} emitida${doc.simulado ? ' (simulada)' : ''}`)
      else toast('No se pudo emitir ahora; la boleta quedó en cola y se enviará automáticamente.', 'aviso', 8000)
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setEnviando(false)
    }
  }
  const imprimir = () => abrirPdf('caja', `/caja/ventas/${venta.id_venta}/boleta.pdf`, `boleta-${d.folio}.pdf`).catch((e) => toast(e.message, 'error'))

  if (!d) return null
  const emitida = d.estado === 'emitido'
  return (
    <div className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
      <h3 className="text-lg font-bold">Boleta electrónica</h3>
      {d.simulado && <Alerta tono="aviso">Modo simulado: Blueline no está configurado. Este documento no tiene validez tributaria.</Alerta>}
      {d.estado === 'no_solicitado' ? (
        <>
          <Campo label="Email del cliente (opcional)" ayuda="Se le enviará la boleta en PDF.">
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="cliente@correo.cl" />
          </Campo>
          <Button size="lg" className="w-full" icon={FileText} disabled={enviando} onClick={generar}>
            {enviando ? 'Generando…' : 'Generar boleta'}
          </Button>
        </>
      ) : (
        <>
          <PasosIntegracion venta={venta} area="caja" onVenta={setVenta} toast={toast} />
          {emitida && (
            <div className="grid gap-2 sm:grid-cols-2">
              <Button icon={Printer} onClick={imprimir}>Imprimir boleta (PDF)</Button>
              {d.url_pdf ? <a href={d.url_pdf} target="_blank" rel="noreferrer" className="inline-flex min-h-12 items-center justify-center gap-2 rounded-xl border-2 border-navy-200 px-5 font-semibold text-navy-900 hover:bg-navy-50"><FileText className="size-5" /> PDF de Blueline</a>
                : <Button variant="outline" disabled>PDF de Blueline no disponible</Button>}
            </div>
          )}
        </>
      )}
    </div>
  )
}

export default function Resultado({ venta: inicial, toast, onNueva }) {
  const [venta, setVenta] = useState(inicial)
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
        <PanelBoleta venta={venta} setVenta={setVenta} toast={toast} />
        <Button variant="success" size="xl" className="w-full" onClick={onNueva}>Nueva venta</Button>
      </div>
    </div>
  )
}
