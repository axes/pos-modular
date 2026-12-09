import { useState } from 'react'
import Modal from '../../components/Modal'
import Button from '../../components/Button'
import { api, pesos } from '../api'
import { Alerta, Campo, Input, Spinner, useCarga } from '../ui'

export default function CierreCaja({ onCerrar, onCerrada }) {
  const { datos } = useCarga(() => api('caja', '/caja/sesion'))
  const [contado, setContado] = useState('')
  const [resultado, setResultado] = useState(null)
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const t = resultado || datos?.turno

  const cerrar = async () => {
    setEnviando(true)
    setError(null)
    try {
      setResultado(await api('caja', '/caja/turno/cerrar', { method: 'POST', body: contado === '' ? {} : { monto_contado: Number(contado) } }))
    } catch (e) {
      setError(e.message)
    } finally {
      setEnviando(false)
    }
  }

  return (
    <Modal label="Cerrar caja" maxWidth="max-w-md">
      <div className="space-y-4 p-6">
        <h2 className="text-xl font-bold text-navy-900">{resultado ? 'Caja cerrada' : 'Cerrar caja'}</h2>
        {!t ? <div className="grid place-items-center py-6"><Spinner /></div> : (
          <dl className="space-y-1.5 rounded-xl bg-slate-50 p-4 text-sm">
            <div className="flex justify-between"><dt>Ventas pagadas</dt><dd className="font-semibold">{t.ventas_por_estado.pagada}</dd></div>
            <div className="flex justify-between"><dt>Total vendido</dt><dd className="font-semibold">{pesos(t.total_vendido)}</dd></div>
            {Object.entries(t.total_por_medio).map(([m, v]) => <div key={m} className="flex justify-between capitalize"><dt>{m}</dt><dd>{pesos(v)}</dd></div>)}
            {t.monto_inicial !== null && <div className="flex justify-between"><dt>Efectivo inicial</dt><dd>{pesos(t.monto_inicial)}</dd></div>}
            {t.efectivo_esperado !== null && <div className="flex justify-between"><dt>Efectivo esperado</dt><dd className="font-semibold">{pesos(t.efectivo_esperado)}</dd></div>}
            {resultado?.diferencia !== null && resultado?.diferencia !== undefined && (
              <div className={`flex justify-between font-bold ${resultado.diferencia === 0 ? 'text-green-700' : 'text-red-700'}`}><dt>Diferencia</dt><dd>{pesos(resultado.diferencia)}</dd></div>
            )}
          </dl>
        )}
        {!resultado && t && (
          <Campo label="Efectivo contado (opcional)" ayuda="Para cuadrar la caja. Puede dejarlo vacío.">
            <Input inputMode="numeric" value={contado} onChange={(e) => setContado(e.target.value.replace(/\D/g, ''))} />
          </Campo>
        )}
        <Alerta tono="error">{error}</Alerta>
        {resultado ? <Button size="lg" className="w-full" onClick={onCerrada}>Finalizar</Button> : (
          <div className="grid grid-cols-2 gap-3">
            <Button variant="outline" onClick={onCerrar}>Volver</Button>
            <Button variant="danger" disabled={enviando || !t} onClick={cerrar}>Cerrar caja</Button>
          </div>
        )}
      </div>
    </Modal>
  )
}
