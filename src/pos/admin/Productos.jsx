import { useState } from 'react'
import { ImagePlus, Plus, Upload } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import Modal from '../../components/Modal'
import { api, pesos } from '../api'
import { Alerta, Campo, Input, Miniatura, Select, Spinner, useCarga } from '../ui'
import { Tabla, Tarjeta, Titulo } from './comunes'

function FormProducto({ p, categorias, onCerrar, onOk }) {
  const [f, setF] = useState({ sku: p?.sku || '', nombre: p?.nombre || '', id_categoria: p?.id_categoria || '', codigo_barras: p?.codigo_barras || '', precio: p?.precio ?? '', activo: p?.activo ?? true })
  const [error, setError] = useState(null)
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })
  const guardar = async () => {
    setError(null)
    const body = { sku: f.sku, nombre: f.nombre, id_categoria: f.id_categoria || null, codigo_barras: f.codigo_barras || null, precio: Number(f.precio || 0) }
    try {
      onOk(p ? await api('admin', `/admin/productos/${p.id_producto}`, { method: 'PATCH', body: { ...body, activo: f.activo } })
        : await api('admin', '/admin/productos', { method: 'POST', body }))
    } catch (e) { setError(e.message) }
  }
  const subir = async (archivo) => {
    const form = new FormData()
    form.append('archivo', archivo)
    try { onOk(await api('admin', `/admin/productos/${p.id_producto}/imagen`, { method: 'POST', form }), false) } catch (e) { setError(e.message) }
  }
  return (
    <Modal label="Producto" maxWidth="max-w-xl">
      <div className="space-y-4 p-6">
        <h2 className="text-xl font-bold text-navy-900">{p ? 'Editar producto' : 'Nuevo producto'}</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          <Campo label="SKU (código Softland)"><Input value={f.sku} onChange={set('sku')} /></Campo>
          <Campo label="Código de barras"><Input value={f.codigo_barras} onChange={set('codigo_barras')} /></Campo>
          <Campo label="Nombre" className="sm:col-span-2"><Input value={f.nombre} onChange={set('nombre')} /></Campo>
          <Campo label="Categoría"><Select value={f.id_categoria} onChange={set('id_categoria')}><option value="">—</option>{categorias.map((c) => <option key={c.id_categoria} value={c.id_categoria}>{c.nombre}</option>)}</Select></Campo>
          <Campo label="Precio de referencia" ayuda="Cada sucursal define su precio"><Input inputMode="numeric" value={f.precio} onChange={(e) => setF({ ...f, precio: e.target.value.replace(/\D/g, '') })} /></Campo>
        </div>
        {p && (
          <div className="flex items-center gap-4">
            <Miniatura p={p} className="size-20 rounded-xl" icono="size-8" />
            <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border-2 border-navy-200 px-4 py-2 font-semibold text-navy-900 hover:bg-navy-50">
              <ImagePlus className="size-5" /> Subir imagen
              <input type="file" accept="image/jpeg,image/png,image/webp" className="hidden" onChange={(e) => e.target.files[0] && subir(e.target.files[0])} />
            </label>
            <label className="flex items-center gap-2"><input type="checkbox" className="size-5" checked={f.activo} onChange={set('activo')} /> Activo</label>
          </div>
        )}
        <Alerta tono="error">{error}</Alerta>
        <div className="grid grid-cols-2 gap-3"><Button variant="outline" onClick={onCerrar}>Cerrar</Button><Button disabled={!f.sku || f.nombre.length < 2} onClick={guardar}>Guardar</Button></div>
      </div>
    </Modal>
  )
}

function Importar({ onCerrar, onOk }) {
  const [archivo, setArchivo] = useState(null)
  const [res, setRes] = useState(null)
  const [error, setError] = useState(null)
  const enviar = async (confirmar) => {
    const form = new FormData()
    form.append('archivo', archivo)
    form.append('confirmar', confirmar ? 'true' : 'false')
    try {
      const r = await api('admin', '/admin/productos/importar', { method: 'POST', form })
      setRes(r)
      if (r.aplicado) onOk(r)
    } catch (e) { setError(e.message) }
  }
  return (
    <Modal label="Importar productos" maxWidth="max-w-3xl">
      <div className="space-y-4 p-6">
        <h2 className="text-xl font-bold text-navy-900">Importar catálogo maestro</h2>
        <p className="text-sm text-slate-600">Columnas: <strong>SKU, Nombre, Categoría, Código de barras, Precio</strong>. Crea o actualiza por SKU.</p>
        <input type="file" accept=".xlsx,.csv" onChange={(e) => { setArchivo(e.target.files[0]); setRes(null) }} />
        <Alerta tono="error">{error}</Alerta>
        {res && (
          <>
            <div className="flex gap-2"><Badge tone="info">Crear {res.crear}</Badge><Badge tone="info">Actualizar {res.actualizar}</Badge><Badge tone={res.con_errores ? 'danger' : 'success'}>{res.con_errores} con errores</Badge></div>
            <Tabla columnas={[{ t: 'Fila' }, { t: 'SKU' }, { t: 'Nombre' }, { t: 'Acción' }, { t: 'Observaciones' }]}
                   filas={res.detalle.map((d) => ({ key: d.fila, celdas: [d.fila, d.sku, d.nombre, d.accion, [...d.errores.map((x) => `✖ ${x}`), ...d.avisos.map((x) => `⚠ ${x}`)].join(' · ') || '—'] }))} />
          </>
        )}
        <div className="flex flex-wrap gap-3">
          <Button variant="outline" onClick={onCerrar}>Cerrar</Button>
          <Button disabled={!archivo} onClick={() => enviar(false)}>Previsualizar</Button>
          {res && !res.aplicado && <Button variant="success" disabled={!!res.con_errores} onClick={() => enviar(true)}>Confirmar importación</Button>}
        </div>
      </div>
    </Modal>
  )
}

export default function Productos({ toast }) {
  const [q, setQ] = useState('')
  const { datos, cargando, recargar } = useCarga(() => api('admin', '/admin/productos', { query: { q } }), [q])
  const cats = useCarga(() => api('admin', '/admin/categorias'), [])
  const [editar, setEditar] = useState(null)
  const [importar, setImportar] = useState(false)
  const [nuevaCat, setNuevaCat] = useState('')
  const crearCat = async () => {
    try { await api('admin', '/admin/categorias', { method: 'POST', body: { nombre: nuevaCat } }); setNuevaCat(''); cats.recargar(); toast('Categoría creada') } catch (e) { toast(e.message, 'error') }
  }
  const nombreCat = Object.fromEntries((cats.datos || []).map((c) => [c.id_categoria, c.nombre]))
  return (
    <>
      <Titulo accion={<><Button variant="outline" icon={Upload} onClick={() => setImportar(true)}>Importar Excel</Button><Button icon={Plus} onClick={() => setEditar('nuevo')}>Nuevo producto</Button></>}>Productos</Titulo>
      <div className="grid gap-4 xl:grid-cols-[1fr_18rem]">
        <Tarjeta>
          <Input className="mb-3 max-w-sm" placeholder="Buscar por nombre, SKU o código" value={q} onChange={(e) => setQ(e.target.value)} />
          {cargando && !datos ? <Spinner /> : (
            <Tabla columnas={[{ t: '' }, { t: 'SKU' }, { t: 'Nombre' }, { t: 'Código de barras' }, { t: 'Categoría' }, { t: 'Precio ref.', derecha: true }, { t: '' }]}
                   filas={(datos || []).map((p) => ({ key: p.id_producto, celdas: [<Miniatura key="m" p={p} className="size-10 rounded-lg" icono="size-5" />, p.sku,
                     <span key="n">{p.nombre}{!p.activo && <Badge tone="neutral" className="ml-2">inactivo</Badge>}</span>, p.codigo_barras || '—', nombreCat[p.id_categoria] || '—', pesos(p.precio),
                     <Button key="e" variant="ghost" onClick={() => setEditar(p)}>Editar</Button>] }))} />
          )}
        </Tarjeta>
        <Tarjeta titulo="Categorías">
          <ul className="mb-3 space-y-1 text-sm">{(cats.datos || []).map((c) => <li key={c.id_categoria} className="flex justify-between"><span>{c.nombre}</span><span className="text-slate-400">{c.id_categoria}</span></li>)}</ul>
          <div className="flex gap-2"><Input value={nuevaCat} placeholder="Nueva categoría" onChange={(e) => setNuevaCat(e.target.value)} /><Button variant="outline" disabled={nuevaCat.length < 2} onClick={crearCat}>+</Button></div>
        </Tarjeta>
      </div>
      {editar && <FormProducto p={editar === 'nuevo' ? null : editar} categorias={cats.datos || []} onCerrar={() => setEditar(null)}
                               onOk={(p, cerrar = true) => { recargar(); toast('Producto guardado'); cerrar ? setEditar(null) : setEditar(p) }} />}
      {importar && <Importar onCerrar={() => setImportar(false)} onOk={(r) => { recargar(); cats.recargar(); toast(`Importación aplicada: ${r.crear} nuevos, ${r.actualizar} actualizados`) }} />}
    </>
  )
}
