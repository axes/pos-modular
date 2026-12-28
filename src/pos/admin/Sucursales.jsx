import { useState } from 'react'
import { Copy, Plus } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import Modal from '../../components/Modal'
import { api } from '../api'
import { Alerta, Campo, Input, Select, useCarga } from '../ui'
import { Tabla, Tarjeta, Titulo } from './comunes'

const VACIA = { nombre: '', tipo: 'evento', direccion: '', fecha_inicio: '', fecha_fin: '', permitir_venta_sin_stock: true,
  erp_cod_bodega: '', erp_cod_vendedor: '', erp_cod_aux: '', copiar_de: '' }

function FormSucursal({ inicial, copiarDe, sucursales, onCerrar, onOk }) {
  const [f, setF] = useState(inicial ? { ...VACIA, ...Object.fromEntries(Object.entries(inicial).map(([k, v]) => [k, v ?? ''])) } : { ...VACIA, copiar_de: copiarDe ?? '' })
  const [error, setError] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const guardar = async () => {
    setError(null)
    const body = { nombre: f.nombre, tipo: f.tipo, direccion: f.direccion || null, fecha_inicio: f.fecha_inicio || null, fecha_fin: f.fecha_fin || null,
      permitir_venta_sin_stock: f.permitir_venta_sin_stock, erp_cod_bodega: f.erp_cod_bodega || null, erp_cod_vendedor: f.erp_cod_vendedor || null, erp_cod_aux: f.erp_cod_aux || null }
    try {
      if (inicial) onOk(await api('admin', `/admin/sucursales/${inicial.id_sucursal}`, { method: 'PATCH', body }))
      else onOk(await api('admin', '/admin/sucursales', { method: 'POST', body: { ...body, copiar_de: f.copiar_de ? Number(f.copiar_de) : null } }))
    } catch (e) { setError(e.message) }
  }
  return (
    <Modal label="Sucursal" maxWidth="max-w-2xl">
      <div className="space-y-4 p-6">
        <h2 className="text-xl font-bold text-navy-900">{inicial ? 'Editar sucursal' : 'Nueva sucursal o evento'}</h2>
        {!inicial && (
          <Campo label="Copiar configuración de (opcional)" ayuda="Copia productos, precios, cajas y códigos Softland. El stock parte en 0.">
            <Select value={f.copiar_de} onChange={set('copiar_de')}>
              <option value="">— No copiar —</option>
              {sucursales.map((s) => <option key={s.id_sucursal} value={s.id_sucursal}>{s.nombre}</option>)}
            </Select>
          </Campo>
        )}
        <div className="grid gap-3 sm:grid-cols-2">
          <Campo label="Nombre" className="sm:col-span-2"><Input value={f.nombre} onChange={set('nombre')} placeholder="Feria del Libro 2027" /></Campo>
          <Campo label="Tipo"><Select value={f.tipo} onChange={set('tipo')}><option value="evento">Evento</option><option value="tienda">Tienda</option><option value="otro">Otro</option></Select></Campo>
          <Campo label="Dirección"><Input value={f.direccion} onChange={set('direccion')} /></Campo>
          <Campo label="Desde"><Input type="date" value={f.fecha_inicio} onChange={set('fecha_inicio')} /></Campo>
          <Campo label="Hasta"><Input type="date" value={f.fecha_fin} onChange={set('fecha_fin')} /></Campo>
          <Campo label="Softland · bodega" ayuda="Vacío = valor por defecto del servidor"><Input value={f.erp_cod_bodega} onChange={set('erp_cod_bodega')} placeholder="EVE" maxLength={10} /></Campo>
          <Campo label="Softland · vendedor"><Input value={f.erp_cod_vendedor} onChange={set('erp_cod_vendedor')} placeholder="VEV" maxLength={4} /></Campo>
          <Campo label="Softland · auxiliar"><Input value={f.erp_cod_aux} onChange={set('erp_cod_aux')} placeholder="AUXTIENDA" maxLength={10} /></Campo>
        </div>
        <label className="flex items-start gap-3 rounded-xl border border-slate-200 p-3">
          <input type="checkbox" className="mt-1 size-5" checked={f.permitir_venta_sin_stock} onChange={set('permitir_venta_sin_stock')} />
          <span><strong>Permitir vender sin stock en sistema</strong><br /><span className="text-sm text-slate-500">El cajero verifica físicamente; la venta queda con observación para revisión.</span></span>
        </label>
        <Alerta tono="error">{error}</Alerta>
        <div className="grid grid-cols-2 gap-3"><Button variant="outline" onClick={onCerrar}>Cancelar</Button><Button disabled={f.nombre.length < 2} onClick={guardar}>Guardar</Button></div>
      </div>
    </Modal>
  )
}

function Cajas({ s, toast }) {
  const { datos, recargar } = useCarga(() => api('admin', `/admin/sucursales/${s.id_sucursal}/terminales`), [s.id_sucursal])
  const [nombre, setNombre] = useState('')
  const crear = async () => {
    try { await api('admin', `/admin/sucursales/${s.id_sucursal}/terminales`, { method: 'POST', body: { nombre } }); setNombre(''); recargar() } catch (e) { toast(e.message, 'error') }
  }
  const alternar = async (t) => {
    try { await api('admin', `/admin/terminales/${t.id_terminal}`, { method: 'PATCH', body: { activo: !t.activo } }); recargar() } catch (e) { toast(e.message, 'error') }
  }
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {(datos || []).map((t) => (
          <button key={t.id_terminal} onClick={() => alternar(t)} title={t.activo ? 'Desactivar' : 'Activar'}
                  className={`rounded-xl border-2 px-3 py-1.5 text-sm font-semibold ${t.activo ? 'border-navy-200 text-navy-900' : 'border-slate-200 text-slate-400 line-through'}`}>
            {t.nombre}{t.tipo === 'totem' ? ' (tótem)' : ''}
          </button>
        ))}
      </div>
      <div className="flex gap-2">
        <Input className="max-w-48" placeholder="Caja 3" value={nombre} onChange={(e) => setNombre(e.target.value)} />
        <Button variant="outline" icon={Plus} disabled={!nombre.trim()} onClick={crear}>Agregar caja</Button>
      </div>
    </div>
  )
}

export default function Sucursales({ sucursales, recargarSucursales, toast }) {
  const [form, setForm] = useState(null)
  const [abierta, setAbierta] = useState(null)
  const cambiarEstado = async (s) => {
    const estado = s.estado === 'activa' ? 'cerrada' : 'activa'
    if (estado === 'cerrada' && !window.confirm(`¿Cerrar "${s.nombre}"? Los cajeros ya no podrán elegirla.`)) return
    try { await api('admin', `/admin/sucursales/${s.id_sucursal}`, { method: 'PATCH', body: { estado } }); recargarSucursales(); toast(`Sucursal ${estado}`) } catch (e) { toast(e.message, 'error') }
  }
  return (
    <>
      <Titulo accion={<Button icon={Plus} onClick={() => setForm('nueva')}>Nueva sucursal</Button>}>Sucursales y cajas</Titulo>
      <Tarjeta>
        <Tabla columnas={[{ t: 'Nombre' }, { t: 'Tipo' }, { t: 'Fechas' }, { t: 'Estado' }, { t: 'Sin stock' }, { t: '' }]}
               filas={sucursales.map((s) => ({ key: s.id_sucursal, celdas: [
                 <button key="n" className="text-left font-semibold text-navy-800 hover:underline" onClick={() => setAbierta(abierta === s.id_sucursal ? null : s.id_sucursal)}>{s.nombre}</button>,
                 <span key="t" className="capitalize">{s.tipo}</span>, `${s.fecha_inicio || '—'} → ${s.fecha_fin || '—'}`,
                 <Badge key="e" tone={s.estado === 'activa' ? 'success' : 'neutral'}>{s.estado}</Badge>,
                 s.permitir_venta_sin_stock ? 'Permitido' : 'Bloqueado',
                 <div key="a" className="flex justify-end gap-1">
                   <Button variant="ghost" onClick={() => setAbierta(abierta === s.id_sucursal ? null : s.id_sucursal)}>Cajas</Button>
                   <Button variant="ghost" onClick={() => setForm(s)}>Editar</Button>
                   <Button variant="ghost" icon={Copy} onClick={() => setForm({ copiar: s })}>Copiar</Button>
                   <Button variant={s.estado === 'activa' ? 'outlineDanger' : 'outline'} onClick={() => cambiarEstado(s)}>{s.estado === 'activa' ? 'Cerrar' : 'Reabrir'}</Button>
                 </div>] }))} vacio="Aún no hay sucursales." />
      </Tarjeta>
      {abierta && (
        <Tarjeta className="mt-4" titulo={`Cajas de ${sucursales.find((s) => s.id_sucursal === abierta)?.nombre}`}>
          <Cajas s={sucursales.find((s) => s.id_sucursal === abierta)} toast={toast} />
        </Tarjeta>
      )}
      {form && (
        <FormSucursal inicial={form === 'nueva' || form.copiar ? null : form} copiarDe={form.copiar?.id_sucursal} sucursales={sucursales}
                      onCerrar={() => setForm(null)}
                      onOk={(s) => { setForm(null); recargarSucursales(); toast(`Sucursal "${s.nombre}" guardada`) }}
                      key={form.copiar ? `c${form.copiar.id_sucursal}` : 'f'} />
      )}
    </>
  )
}
