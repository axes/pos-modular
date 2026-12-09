import { useMemo, useState } from 'react'
import { Download, EyeOff, Plus, Trash2, Upload } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import { api, descargar, fechaHora, pesos } from '../api'
import { Alerta, Campo, Input, Miniatura, Select, Spinner, useCarga } from '../ui'
import { SelectorSucursal, Tabla, Tarjeta, Titulo } from './comunes'

const MOTIVOS = [['merma', 'Merma'], ['dano', 'Daño'], ['perdida', 'Pérdida / hurto'], ['devolucion_bodega', 'Devolución a bodega'],
  ['correccion_conteo', 'Corrección de conteo'], ['otro', 'Otro (con observación)']]
const TIPOS_MOV = { asignacion_inicial: 'Asignación inicial', incremento: 'Incremento', decremento: 'Decremento', venta: 'Venta', anulacion_venta: 'Anulación' }

function PrecioEditable({ valor, nulo = false, onGuardar }) {
  const [v, setV] = useState(valor ?? '')
  const guardar = () => {
    const nuevo = v === '' ? null : Number(v)
    if (nuevo === (valor ?? null)) return
    if (nuevo === null && !nulo) return setV(valor ?? '')
    onGuardar(nuevo)
  }
  return <input className="h-9 w-28 rounded-lg border border-slate-200 px-2 text-right tabular-nums focus:border-navy-500 focus:outline-none" inputMode="numeric"
                value={v} placeholder={nulo ? '—' : ''} onChange={(e) => setV(e.target.value.replace(/\D/g, ''))} onBlur={guardar}
                onKeyDown={(e) => e.key === 'Enter' && e.currentTarget.blur()} />
}

function Surtido({ sid, toast }) {
  const { datos, cargando, recargar } = useCarga(() => api('admin', `/admin/sucursales/${sid}/surtido`), [sid])
  const [q, setQ] = useState('')
  const [conStock, setConStock] = useState(false)
  const [agregar, setAgregar] = useState('')
  const productos = useCarga(() => api('admin', '/admin/productos', { query: { incluir_inactivos: false } }), [])
  const guardar = async (pid, cambios) => {
    try { await api('admin', `/admin/sucursales/${sid}/surtido/${pid}`, { method: 'PUT', body: cambios }); recargar() } catch (e) { toast(e.message, 'error'); recargar() }
  }
  const quitar = async (p) => {
    try { const r = await api('admin', `/admin/sucursales/${sid}/surtido/${p.id_producto}`, { method: 'DELETE' }); toast(r.accion === 'oculto' ? 'Tenía movimientos: se ocultó' : 'Quitado del surtido'); recargar() } catch (e) { toast(e.message, 'error') }
  }
  const lista = (datos || []).filter((p) => (!conStock || p.stock > 0)).filter((p) => !q || `${p.nombre} ${p.sku} ${p.codigo_barras || ''}`.toLowerCase().includes(q.toLowerCase()))
  const fuera = (productos.datos || []).filter((p) => !(datos || []).some((s) => s.id_producto === p.id_producto))
  return (
    <Tarjeta titulo={`Surtido (${datos?.length ?? 0} productos)`} accion={
      <div className="flex flex-wrap gap-2">
        <Select className="h-10 max-w-64" value={agregar} onChange={(e) => setAgregar(e.target.value)}>
          <option value="">Agregar producto…</option>
          {fuera.map((p) => <option key={p.id_producto} value={p.id_producto}>{p.sku} · {p.nombre}</option>)}
        </Select>
        <Button variant="outline" icon={Plus} disabled={!agregar} onClick={async () => { await guardar(agregar, {}); setAgregar('') }}>Agregar</Button>
      </div>}>
      <div className="mb-3 flex flex-wrap items-center gap-4">
        <Input className="max-w-sm" placeholder="Filtrar" value={q} onChange={(e) => setQ(e.target.value)} />
        <label className="flex items-center gap-2 text-sm font-semibold"><input type="checkbox" className="size-5" checked={conStock} onChange={(e) => setConStock(e.target.checked)} /> Solo con stock</label>
      </div>
      {cargando && !datos ? <Spinner /> : (
        <Tabla columnas={[{ t: '' }, { t: 'Producto' }, { t: 'Stock', derecha: true }, { t: 'Precio normal', derecha: true }, { t: 'Precio evento', derecha: true }, { t: 'Se cobra', derecha: true }, { t: '' }]}
               vacio="Sin productos. Use la carga Excel o agregue productos."
               filas={lista.map((p) => ({ key: `${p.id_producto}-${p.precio_normal}-${p.precio_evento}`, celdas: [
                 <Miniatura key="m" p={p} className="size-10 rounded-lg" icono="size-5" />,
                 <div key="n"><div className="font-semibold">{p.nombre}</div><div className="text-xs text-slate-500">{p.sku}{p.codigo_barras ? ` · ${p.codigo_barras}` : ''}{!p.visible && ' · oculto'}</div></div>,
                 <span key="s" className={p.stock < 0 ? 'font-bold text-red-600' : ''}>{p.stock}</span>,
                 <PrecioEditable key="pn" valor={p.precio_normal} onGuardar={(v) => guardar(p.id_producto, { precio_normal: v })} />,
                 <PrecioEditable key="pe" nulo valor={p.precio_evento} onGuardar={(v) => guardar(p.id_producto, { precio_evento: v })} />,
                 <strong key="c">{pesos(p.precio)}</strong>,
                 <div key="a" className="flex justify-end gap-1">
                   {!p.visible ? <Button variant="ghost" onClick={() => guardar(p.id_producto, { visible: true })}>Mostrar</Button>
                     : <Button variant="ghost" icon={EyeOff} onClick={() => guardar(p.id_producto, { visible: false })} title="Ocultar en caja" />}
                   <Button variant="ghost" icon={Trash2} onClick={() => quitar(p)} title="Quitar del surtido" />
                 </div>] }))} />
      )}
    </Tarjeta>
  )
}

function Carga({ sid, toast }) {
  const [archivo, setArchivo] = useState(null)
  const [doc, setDoc] = useState('')
  const [res, setRes] = useState(null)
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const enviar = async (accion) => {
    setEnviando(true)
    setError(null)
    const form = new FormData()
    form.append('archivo', archivo)
    if (accion === 'confirmar' && doc) form.append('documento_referencia', doc)
    try {
      const r = await api('admin', `/admin/sucursales/${sid}/cargas/${accion}`, { method: 'POST', form })
      setRes(r)
      if (r.aplicado) toast(`Carga aplicada: ${r.unidades} unidades en ${r.filas} productos`)
    } catch (e) { setError(e.message) } finally { setEnviando(false) }
  }
  return (
    <Tarjeta titulo="Carga de stock y precios desde Excel" accion={<Button variant="outline" icon={Download} onClick={() => descargar('admin', '/admin/cargas/plantilla', 'plantilla.xlsx')}>Plantilla</Button>}>
      <p className="mb-3 text-sm text-slate-600">Columnas: <strong>SKU, Nombre Producto, Cantidad, Precio Normal, Precio Evento</strong> (.xlsx o .csv). Primero se previsualiza; nada se guarda hasta confirmar.</p>
      <div className="grid gap-3 sm:grid-cols-[1fr_16rem_auto] sm:items-end">
        <Campo label="Archivo"><input type="file" accept=".xlsx,.csv" className="block w-full text-sm" onChange={(e) => { setArchivo(e.target.files[0] || null); setRes(null) }} /></Campo>
        <Campo label="Documento de referencia" ayuda="N° guía de despacho (opcional)"><Input value={doc} onChange={(e) => setDoc(e.target.value)} /></Campo>
        <Button icon={Upload} disabled={!archivo || enviando} onClick={() => enviar('previsualizar')}>Previsualizar</Button>
      </div>
      <Alerta tono="error" className="mt-3">{error}</Alerta>
      {res && (
        <div className="mt-4 space-y-3">
          <div className="flex flex-wrap gap-2">
            <Badge tone="info">{res.filas} filas</Badge><Badge tone="info">{res.unidades} unidades</Badge>
            <Badge tone={res.con_errores ? 'danger' : 'success'}>{res.con_errores} con errores</Badge>
            <Badge tone={res.con_avisos ? 'warn' : 'neutral'}>{res.con_avisos} con avisos</Badge>
            {res.aplicado && <Badge tone="success">Aplicada</Badge>}
          </div>
          <Tabla columnas={[{ t: 'Fila' }, { t: 'SKU' }, { t: 'Producto' }, { t: 'Cant.', derecha: true }, { t: 'Normal', derecha: true }, { t: 'Evento', derecha: true }, { t: 'Stock →', derecha: true }, { t: 'Acción' }, { t: 'Observaciones' }]}
                 filas={res.detalle.map((d) => ({ key: d.fila, celdas: [d.fila, d.sku, d.nombre, d.cantidad ?? '—', pesos(d.precio_normal), pesos(d.precio_evento), `${d.stock_actual} → ${d.stock_resultante}`,
                   d.accion ? TIPOS_MOV[d.accion] || 'Solo precio' : '—',
                   <div key="o" className="space-y-0.5">{d.errores.map((x) => <div key={x} className="text-red-600">✖ {x}</div>)}{d.avisos.map((x) => <div key={x} className="text-amber-700">⚠ {x}</div>)}</div>] }))} />
          {!res.aplicado && (
            <Button variant="success" size="lg" disabled={!!res.con_errores || enviando} onClick={() => enviar('confirmar')}>
              {res.con_errores ? 'Corrija los errores para confirmar' : `Confirmar carga (${res.unidades} unidades)`}
            </Button>
          )}
        </div>
      )}
    </Tarjeta>
  )
}

function Ajuste({ sid, toast }) {
  const surtido = useCarga(() => api('admin', `/admin/sucursales/${sid}/surtido`), [sid])
  const [tipo, setTipo] = useState('decremento')
  const [motivo, setMotivo] = useState('')
  const [obs, setObs] = useState('')
  const [doc, setDoc] = useState('')
  const [items, setItems] = useState([{ id_producto: '', cantidad: '' }])
  const [error, setError] = useState(null)
  const valido = items.every((i) => i.id_producto && Number(i.cantidad) > 0) && (tipo !== 'decremento' || motivo) && (motivo !== 'otro' || obs.trim())
  const guardar = async () => {
    setError(null)
    try {
      await api('admin', `/admin/sucursales/${sid}/stock/ajustes`, { method: 'POST', body: {
        tipo, motivo: motivo || null, observacion: obs || null, documento_referencia: doc || null,
        items: items.map((i) => ({ id_producto: i.id_producto, cantidad: Number(i.cantidad) })) } })
      toast('Ajuste registrado')
      setItems([{ id_producto: '', cantidad: '' }]); setObs(''); setDoc('')
      surtido.recargar()
    } catch (e) { setError(e.message) }
  }
  return (
    <Tarjeta titulo="Ajuste manual de stock">
      <div className="grid gap-3 sm:grid-cols-2">
        <Campo label="Tipo"><Select value={tipo} onChange={(e) => setTipo(e.target.value)}>
          <option value="decremento">Decremento (merma, daño…)</option><option value="incremento">Incremento (nuevo stock asignado)</option><option value="asignacion_inicial">Asignación inicial</option>
        </Select></Campo>
        <Campo label={tipo === 'decremento' ? 'Motivo (obligatorio)' : 'Motivo'}><Select value={motivo} onChange={(e) => setMotivo(e.target.value)}>
          <option value="">—</option>{(tipo === 'decremento' ? MOTIVOS : [['reposicion', 'Reposición'], ['otro', 'Otro']]).map(([v, t]) => <option key={v} value={v}>{t}</option>)}
        </Select></Campo>
        <Campo label="Observación"><Input value={obs} onChange={(e) => setObs(e.target.value)} maxLength={300} /></Campo>
        <Campo label="Documento de referencia"><Input value={doc} onChange={(e) => setDoc(e.target.value)} maxLength={100} /></Campo>
      </div>
      <div className="mt-4 space-y-2">
        {items.map((it, i) => (
          <div key={i} className="flex gap-2">
            <Select value={it.id_producto} onChange={(e) => setItems(items.map((x, j) => (j === i ? { ...x, id_producto: e.target.value } : x)))}>
              <option value="">Producto…</option>
              {(surtido.datos || []).map((p) => <option key={p.id_producto} value={p.id_producto}>{p.sku} · {p.nombre} (stock {p.stock})</option>)}
            </Select>
            <Input className="max-w-28" inputMode="numeric" placeholder="Cant." value={it.cantidad} onChange={(e) => setItems(items.map((x, j) => (j === i ? { ...x, cantidad: e.target.value.replace(/\D/g, '') } : x)))} />
            {items.length > 1 && <Button variant="ghost" icon={Trash2} onClick={() => setItems(items.filter((_, j) => j !== i))} />}
          </div>
        ))}
        <Button variant="ghost" icon={Plus} onClick={() => setItems([...items, { id_producto: '', cantidad: '' }])}>Otro producto</Button>
      </div>
      <Alerta tono="error" className="mt-3">{error}</Alerta>
      <Button className="mt-3" disabled={!valido} onClick={guardar}>Registrar ajuste</Button>
    </Tarjeta>
  )
}

function Movimientos({ sid }) {
  const [tipo, setTipo] = useState('')
  const { datos, cargando } = useCarga(() => api('admin', `/admin/sucursales/${sid}/stock/movimientos`, { query: { tipo } }), [sid, tipo])
  return (
    <Tarjeta titulo="Movimientos de stock" accion={<Select className="h-10 max-w-56" value={tipo} onChange={(e) => setTipo(e.target.value)}>
      <option value="">Todos</option>{Object.entries(TIPOS_MOV).map(([v, t]) => <option key={v} value={v}>{t}</option>)}</Select>}>
      {cargando && !datos ? <Spinner /> : (
        <Tabla columnas={[{ t: 'Fecha' }, { t: 'Producto' }, { t: 'Tipo' }, { t: 'Cant.', derecha: true }, { t: 'Saldo', derecha: true }, { t: 'Motivo / obs.' }, { t: 'Documento' }, { t: 'Usuario' }]}
               filas={(datos || []).map((m) => ({ key: m.id_movimiento, celdas: [fechaHora(m.fecha), m.producto, TIPOS_MOV[m.tipo],
                 <span key="c" className={m.cantidad < 0 ? 'text-red-600' : 'text-green-700'}>{m.cantidad > 0 ? '+' : ''}{m.cantidad}</span>, m.saldo,
                 [m.motivo, m.observacion].filter(Boolean).join(' · ') || '—', m.documento_referencia || (m.id_venta ? `V-${String(m.id_venta).padStart(6, '0')}` : '—'), m.usuario || '—'] }))}
               vacio="Sin movimientos." />
      )}
    </Tarjeta>
  )
}

const TABS = [['surtido', 'Surtido y precios'], ['carga', 'Carga Excel'], ['ajuste', 'Ajuste manual'], ['movimientos', 'Movimientos']]

export default function Stock({ sucursal, setSucursal, sucursales, toast }) {
  const [tab, setTab] = useState('surtido')
  const vistas = useMemo(() => ({ surtido: Surtido, carga: Carga, ajuste: Ajuste, movimientos: Movimientos }), [])
  const Vista = vistas[tab]
  return (
    <>
      <Titulo accion={<SelectorSucursal sucursal={sucursal} setSucursal={setSucursal} sucursales={sucursales} />}>Surtido y stock</Titulo>
      <div className="mb-4 flex flex-wrap gap-2" role="tablist">
        {TABS.map(([id, t]) => (
          <button key={id} role="tab" aria-selected={tab === id} onClick={() => setTab(id)}
                  className={`rounded-xl border-2 px-4 py-2 text-sm font-semibold ${tab === id ? 'border-navy-900 bg-navy-900 text-white' : 'border-slate-200 bg-white'}`}>{t}</button>
        ))}
      </div>
      {sucursal ? <Vista sid={sucursal} toast={toast} key={sucursal} /> : <Alerta tono="info">Cree una sucursal primero.</Alerta>}
    </>
  )
}
