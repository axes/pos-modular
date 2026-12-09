import { useMemo, useState } from 'react'
import { Banknote, CreditCard } from 'lucide-react'
import Modal from '../../components/Modal'
import Button from '../../components/Button'
import { api, pesos } from '../api'
import { Alerta, Campo, Input, Select } from '../ui'

const nuevaClave = () => (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`)

export default function ModalPago({ venta, onCerrar, onPagada }) {
  const [medio, setMedio] = useState('tarjeta')
  const [codigo, setCodigo] = useState('')
  const [tipo, setTipo] = useState('')
  const [cuotas, setCuotas] = useState('')
  const [recibido, setRecibido] = useState('')
  const [email, setEmail] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const clave = useMemo(nuevaClave, [])
  const total = venta.total
  const vuelto = recibido === '' ? 0 : Number(recibido) - total
  const sugeridos = [...new Set([total, Math.ceil(total / 1000) * 1000, Math.ceil(total / 10000) * 10000, Math.ceil(total / 20000) * 20000])]

  const valido = medio === 'tarjeta' ? codigo.trim().length >= 3 : recibido === '' || Number(recibido) >= total

  const pagar = async () => {
    setEnviando(true)
    setError(null)
    const body = { medio, clave_idempotencia: clave, email_cliente: email.trim() || null }
    if (medio === 'tarjeta') Object.assign(body, { codigo_transaccion: codigo.trim(), tipo_tarjeta: tipo || null, cuotas: cuotas ? Number(cuotas) : null })
    else body.monto_recibido = recibido === '' ? total : Number(recibido)
    try {
      onPagada(await api('caja', `/caja/ventas/${venta.id_venta}/pagar`, { method: 'POST', body }))
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <Modal label="Cobrar" maxWidth="max-w-xl">
      <div className="space-y-5 p-6">
        <div className="flex items-end justify-between">
          <h2 className="text-2xl font-bold text-navy-900">Cobrar</h2>
          <span className="text-4xl font-extrabold tabular-nums text-navy-900">{pesos(total)}</span>
        </div>
        <div className="grid grid-cols-2 gap-3">
          {[['tarjeta', CreditCard, 'Tarjeta (Transbank)'], ['efectivo', Banknote, 'Efectivo']].map(([id, Icon, txt]) => (
            <button key={id} onClick={() => setMedio(id)} aria-pressed={medio === id}
                    className={`flex h-20 flex-col items-center justify-center gap-1 rounded-xl border-2 font-semibold ${medio === id ? 'border-navy-900 bg-navy-50 text-navy-900' : 'border-slate-200 text-slate-600'}`}>
              <Icon className="size-7" />{txt}
            </button>
          ))}
        </div>
        {medio === 'tarjeta' ? (
          <div className="space-y-3">
            <Alerta tono="info">Cobre {pesos(total)} en la máquina Transbank y, una vez aprobado, ingrese el código de transacción del voucher.</Alerta>
            <Campo label="Código de transacción (voucher)">
              <Input autoFocus value={codigo} onChange={(e) => setCodigo(e.target.value)} maxLength={60} />
            </Campo>
            <div className="grid grid-cols-2 gap-3">
              <Campo label="Tipo (opcional)">
                <Select value={tipo} onChange={(e) => setTipo(e.target.value)}>
                  <option value="">—</option><option value="credito">Crédito</option><option value="debito">Débito</option><option value="prepago">Prepago</option>
                </Select>
              </Campo>
              <Campo label="Cuotas (opcional)"><Input inputMode="numeric" value={cuotas} onChange={(e) => setCuotas(e.target.value.replace(/\D/g, '').slice(0, 2))} /></Campo>
            </div>
          </div>
        ) : (
          <div className="space-y-3">
            <Campo label="Monto recibido">
              <Input autoFocus inputMode="numeric" placeholder={pesos(total)} value={recibido} onChange={(e) => setRecibido(e.target.value.replace(/\D/g, ''))} />
            </Campo>
            <div className="flex flex-wrap gap-2">
              {sugeridos.map((m) => <Button key={m} variant="outline" onClick={() => setRecibido(String(m))}>{pesos(m)}</Button>)}
            </div>
            <div className={`flex justify-between rounded-xl px-4 py-3 text-lg font-bold ${vuelto < 0 ? 'bg-red-50 text-red-700' : 'bg-green-50 text-green-800'}`}>
              <span>{vuelto < 0 ? 'Falta' : 'Vuelto'}</span><span className="tabular-nums">{pesos(Math.abs(vuelto))}</span>
            </div>
          </div>
        )}
        <Campo label="Email del cliente (opcional)" ayuda="Para enviarle la boleta.">
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </Campo>
        <Alerta tono="error">{error}</Alerta>
        <div className="grid grid-cols-[1fr_2fr] gap-3">
          <Button variant="outline" size="lg" onClick={onCerrar} disabled={enviando}>Volver</Button>
          <Button variant="success" size="lg" disabled={!valido || enviando} onClick={pagar}>{enviando ? 'Registrando…' : 'PAGAR'}</Button>
        </div>
      </div>
    </Modal>
  )
}
