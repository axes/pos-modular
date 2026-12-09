import { useState } from 'react'
import Logo from '../../components/Logo'
import Button from '../../components/Button'
import { api } from '../api'
import { Alerta, Campo, Input } from '../ui'

export default function InicioCaja({ ses, onOk, onSalir }) {
  const [monto, setMonto] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)

  const iniciar = async (conMonto) => {
    setEnviando(true)
    setError(null)
    try {
      await api('caja', '/caja/turno', { method: 'POST', body: conMonto && monto !== '' ? { monto_inicial: Number(monto) } : {} })
      onOk()
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <div className="flex min-h-full items-center justify-center bg-slate-100 p-5">
      <div className="w-full max-w-md space-y-5 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <Logo />
        <div>
          <h1 className="text-2xl font-bold text-navy-900">Iniciar caja</h1>
          <p className="text-slate-600">{ses.sucursal.nombre} · {ses.terminal.nombre} · {ses.usuario.nombre}</p>
        </div>
        <Campo label="Efectivo inicial (opcional)" ayuda="Solo si quiere cuadrar el efectivo al cerrar.">
          <Input inputMode="numeric" placeholder="$ 0" value={monto} onChange={(e) => setMonto(e.target.value.replace(/\D/g, ''))} />
        </Campo>
        <Alerta tono="error">{error}</Alerta>
        <div className="grid gap-2">
          <Button variant="success" size="lg" disabled={enviando || monto === ''} onClick={() => iniciar(true)}>Confirmar e iniciar</Button>
          <Button variant="outline" size="lg" disabled={enviando} onClick={() => iniciar(false)}>Iniciar sin monto</Button>
          <Button variant="ghost" onClick={onSalir}>Volver</Button>
        </div>
      </div>
    </div>
  )
}
