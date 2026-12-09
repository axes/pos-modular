import { useState } from 'react'
import Modal from '../../components/Modal'
import Button from '../../components/Button'
import { api, pesos } from '../api'
import { Alerta, Campo, Input } from '../ui'

export default function ModalPrecio({ venta, linea, onCerrar, onOk }) {
  const [precio, setPrecio] = useState(String(linea.precio_unitario))
  const [motivo, setMotivo] = useState('')
  const [admin, setAdmin] = useState('')
  const [pin, setPin] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const n = Number(precio || 0)
  const requiereAut = n < linea.precio_lista

  const guardar = async () => {
    setEnviando(true)
    setError(null)
    try {
      const body = { precio_unitario: n, motivo: motivo || null }
      if (requiereAut) body.autorizacion = { username: admin.trim(), pin }
      onOk(await api('caja', `/caja/ventas/${venta.id_venta}/items/${linea.id_producto}/precio`, { method: 'PUT', body }))
    } catch (e) {
      setError(e.message)
      setEnviando(false)
    }
  }

  return (
    <Modal label="Cambiar precio" maxWidth="max-w-md">
      <div className="space-y-4 p-6">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Cambiar precio</h2>
          <p className="text-slate-600">{linea.nombre} · {linea.cantidad} unidad(es)</p>
          <p className="text-sm text-slate-500">Precio vigente en la sucursal: <strong>{pesos(linea.precio_lista)}</strong></p>
        </div>
        <Campo label="Nuevo precio por unidad" ayuda={`Aplica a todas las unidades. Total línea: ${pesos(n * linea.cantidad)}`}>
          <Input inputMode="numeric" autoFocus value={precio} onChange={(e) => setPrecio(e.target.value.replace(/\D/g, ''))} />
        </Campo>
        {n > linea.precio_lista && <Alerta tono="aviso">No puede superar el precio vigente.</Alerta>}
        {requiereAut && (
          <div className="space-y-3 rounded-xl border border-amber-200 bg-amber-50 p-4">
            <p className="text-sm font-semibold text-amber-900">Descuento de {pesos((linea.precio_lista - n) * linea.cantidad)}: requiere autorización de un administrador</p>
            <Campo label="Motivo (opcional)"><Input value={motivo} onChange={(e) => setMotivo(e.target.value)} maxLength={200} /></Campo>
            <div className="grid grid-cols-2 gap-3">
              <Campo label="Usuario administrador"><Input value={admin} autoCapitalize="none" onChange={(e) => setAdmin(e.target.value)} /></Campo>
              <Campo label="PIN de autorización"><Input type="password" inputMode="numeric" value={pin} maxLength={6} onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))} /></Campo>
            </div>
          </div>
        )}
        <Alerta tono="error">{error}</Alerta>
        <div className="grid grid-cols-2 gap-3">
          <Button variant="outline" onClick={onCerrar}>Volver</Button>
          <Button disabled={enviando || precio === '' || n > linea.precio_lista || (requiereAut && (!admin || pin.length < 4))} onClick={guardar}>
            {requiereAut ? 'Autorizar' : 'Guardar'}
          </Button>
        </div>
      </div>
    </Modal>
  )
}
