import { useState } from 'react'
import { Plus } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import Modal from '../../components/Modal'
import { api } from '../api'
import { Alerta, Campo, Input, Select, useCarga } from '../ui'
import { Tabla, Tarjeta, Titulo } from './comunes'

function FormUsuario({ u, onCerrar, onOk }) {
  const [f, setF] = useState({ username: '', nombre: u?.nombre || '', perfil: u?.perfil || 'cajero', clave: '' })
  const [error, setError] = useState(null)
  const esCajero = f.perfil === 'cajero'
  const guardar = async () => {
    setError(null)
    try {
      if (u) {
        const body = { nombre: f.nombre }
        if (f.clave) body[esCajero ? 'pin' : 'password'] = f.clave
        onOk(await api('admin', `/admin/usuarios/${u.id_usuario}`, { method: 'PATCH', body }))
      } else {
        onOk(await api('admin', '/admin/usuarios', { method: 'POST', body: { username: f.username, nombre: f.nombre, perfil: f.perfil, [esCajero ? 'pin' : 'password']: f.clave } }))
      }
    } catch (e) { setError(e.message) }
  }
  return (
    <Modal label="Usuario" maxWidth="max-w-md">
      <div className="space-y-4 p-6">
        <h2 className="text-xl font-bold text-navy-900">{u ? `Editar ${u.username}` : 'Nuevo usuario'}</h2>
        {!u && <Campo label="Usuario"><Input value={f.username} autoCapitalize="none" onChange={(e) => setF({ ...f, username: e.target.value })} /></Campo>}
        <Campo label="Nombre"><Input value={f.nombre} onChange={(e) => setF({ ...f, nombre: e.target.value })} /></Campo>
        {!u && <Campo label="Perfil"><Select value={f.perfil} onChange={(e) => setF({ ...f, perfil: e.target.value, clave: '' })}><option value="cajero">Cajero</option><option value="administrador">Administrador</option></Select></Campo>}
        <Campo label={esCajero ? (u ? 'Nuevo PIN (4 dígitos, opcional)' : 'PIN (4 dígitos)') : (u ? 'Nueva contraseña (opcional)' : 'Contraseña (mín. 8)')}>
          <Input type="password" inputMode={esCajero ? 'numeric' : 'text'} maxLength={esCajero ? 4 : 128} value={f.clave}
                 onChange={(e) => setF({ ...f, clave: esCajero ? e.target.value.replace(/\D/g, '') : e.target.value })} />
        </Campo>
        <Alerta tono="error">{error}</Alerta>
        <div className="grid grid-cols-2 gap-3"><Button variant="outline" onClick={onCerrar}>Cancelar</Button><Button onClick={guardar}>Guardar</Button></div>
      </div>
    </Modal>
  )
}

export default function Usuarios({ toast, yo }) {
  const { datos, recargar } = useCarga(() => api('admin', '/admin/usuarios'), [])
  const [form, setForm] = useState(null)
  const alternar = async (u) => {
    try { await api('admin', `/admin/usuarios/${u.id_usuario}`, { method: 'PATCH', body: { activo: !u.activo } }); recargar() } catch (e) { toast(e.message, 'error') }
  }
  return (
    <>
      <Titulo accion={<Button icon={Plus} onClick={() => setForm('nuevo')}>Nuevo usuario</Button>}>Usuarios</Titulo>
      <Tarjeta>
        <Tabla columnas={[{ t: 'Usuario' }, { t: 'Nombre' }, { t: 'Perfil' }, { t: 'Estado' }, { t: '' }]}
               filas={(datos || []).map((u) => ({ key: u.id_usuario, celdas: [u.username, u.nombre, <span key="p" className="capitalize">{u.perfil}</span>,
                 <Badge key="e" tone={u.activo ? 'success' : 'neutral'}>{u.activo ? 'activo' : 'inactivo'}</Badge>,
                 <div key="a" className="flex justify-end gap-1">
                   <Button variant="ghost" onClick={() => setForm(u)}>{u.perfil === 'cajero' ? 'Editar / PIN' : 'Editar'}</Button>
                   {u.id_usuario !== yo.id_usuario && <Button variant="ghost" onClick={() => alternar(u)}>{u.activo ? 'Desactivar' : 'Activar'}</Button>}
                 </div>] }))} />
      </Tarjeta>
      {form && <FormUsuario u={form === 'nuevo' ? null : form} onCerrar={() => setForm(null)} onOk={() => { setForm(null); recargar(); toast('Usuario guardado') }} />}
    </>
  )
}
