import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Camera, ChevronUp, LayoutGrid, ListOrdered, LogOut, Lock, Pencil, ScanBarcode, Search, ShoppingCart, Trash2, X } from 'lucide-react'
import Logo from '../../components/Logo'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import QtyControl from '../../components/QtyControl'
import { api, pesos, pref } from '../api'
import { Miniatura, Semaforo, Spinner, Vacio } from '../ui'
import ModalPrecio from './ModalPrecio'
import ModalPago from './ModalPago'
import Resultado from './Resultado'
import VentasTurno from './VentasTurno'
import CierreCaja from './CierreCaja'
import EscanerCamara from './EscanerCamara'

// En pantallas táctiles no se enfoca el lector automáticamente: abriría el teclado en cada acción.
const TACTIL = typeof window !== 'undefined' && window.matchMedia?.('(pointer: coarse)').matches

const DISP = { disponible: ['success', 'Disponible'], pocas: ['warn', 'Pocas'], agotado: ['danger', 'Sin stock'] }

export default function PantallaVenta({ ses, toast, onSalir, onCerrada }) {
  const [catalogo, setCatalogo] = useState(null)
  const [categorias, setCategorias] = useState([])
  const [q, setQ] = useState('')
  const [categoria, setCategoria] = useState('')
  const [soloStock, setSoloStock] = useState(() => pref.get('solo_con_stock', true))
  const [venta, setVenta] = useState(null)
  const [ocupado, setOcupado] = useState(false)
  const [modal, setModal] = useState(null) // precio | pago | ventas | cierre | camara
  const [lineaPrecio, setLineaPrecio] = useState(null)
  const [pagada, setPagada] = useState(null)
  const [verCarro, setVerCarro] = useState(false) // panel de venta en móvil
  const codigoRef = useRef(null)

  const cargarCatalogo = useCallback(() => api('caja', '/caja/catalogo').then(setCatalogo).catch((e) => toast(e.message, 'error')), [toast])

  useEffect(() => {
    cargarCatalogo()
    api('caja', '/categorias').then(setCategorias).catch(() => {})
    // Retoma la venta en curso del turno (p. ej. tras recargar la página).
    api('caja', '/caja/ventas').then((vs) => setVenta(vs.find((v) => v.estado === 'abierta') || null)).catch(() => {})
  }, [cargarCatalogo])

  const enfocarLector = () => { if (!TACTIL) setTimeout(() => codigoRef.current?.focus(), 50) }

  const conVenta = async () => {
    if (venta && venta.estado === 'abierta') return venta
    const v = await api('caja', '/caja/ventas', { method: 'POST' })
    setVenta(v)
    return v
  }

  const ejecutar = async (fn) => {
    if (ocupado) return
    setOcupado(true)
    try {
      const v = await fn()
      if (v) {
        setVenta(v)
        v.advertencias?.forEach((a) => toast(a, 'aviso', 8000))
      }
      return v
    } catch (e) {
      toast(e.message, 'error', 6000)
    } finally {
      setOcupado(false)
    }
  }

  const agregar = (body) => ejecutar(async () => {
    const v = await conVenta()
    return api('caja', `/caja/ventas/${v.id_venta}/items`, { method: 'POST', body })
  })

  const leerCodigo = async (e) => {
    e.preventDefault()
    const codigo = e.target.codigo.value.trim()
    e.target.reset()
    if (codigo) await agregar({ codigo })
    enfocarLector()
  }

  const cantidad = (pid, n) => ejecutar(() => api('caja', `/caja/ventas/${venta.id_venta}/items/${pid}`, { method: 'PUT', body: { cantidad: n } }))
  const quitar = (pid) => ejecutar(() => api('caja', `/caja/ventas/${venta.id_venta}/items/${pid}`, { method: 'DELETE' }))
  const cancelar = () => {
    if (!window.confirm('¿Cancelar la venta actual? Se descartan los productos (no afecta el stock).')) return
    ejecutar(async () => {
      await api('caja', `/caja/ventas/${venta.id_venta}/cancelar`, { method: 'POST' })
      setVenta(null)
      setVerCarro(false)
      enfocarLector()
    })
  }

  const enCarroIds = useMemo(() => new Set((venta?.detalles || []).map((d) => d.id_producto)), [venta])
  const visibles = useMemo(() => {
    if (!catalogo) return []
    const t = q.trim().toLowerCase()
    return catalogo.filter((p) => (!soloStock || p.stock > 0 || enCarroIds.has(p.id_producto))
      && (!categoria || p.id_categoria === categoria)
      && (!t || p.nombre.toLowerCase().includes(t) || p.sku.toLowerCase().includes(t) || (p.codigo_barras || '').includes(t)))
  }, [catalogo, q, categoria, soloStock, enCarroIds])
  const base = soloStock ? (catalogo || []).filter((p) => p.stock > 0) : catalogo || []
  const catsUsadas = categorias.filter((c) => base.some((p) => p.id_categoria === c.id_categoria))
  const ocultos = soloStock ? (catalogo || []).filter((p) => p.stock <= 0).length : 0
  const alternarStock = () => { setSoloStock(!soloStock); pref.set('solo_con_stock', !soloStock) }
  const enCarro = Object.fromEntries((venta?.detalles || []).map((d) => [d.id_producto, d.cantidad]))
  const lineas = venta?.estado === 'abierta' ? venta.detalles : []
  const unidades = lineas.reduce((n, d) => n + d.cantidad, 0)
  const total = lineas.length ? venta.total : 0

  if (pagada) {
    return (
      <Resultado venta={pagada} toast={toast} onNueva={() => { setPagada(null); setVenta(null); cargarCatalogo(); enfocarLector() }} />
    )
  }

  return (
    <div className="flex h-full flex-col bg-slate-50">
      <header className="flex items-center justify-between gap-3 border-b border-slate-200 bg-white px-3 py-2 lg:px-4 lg:py-2.5">
        <div className="flex min-w-0 items-center gap-3 lg:gap-4">
          <div className="hidden sm:block"><Logo /></div>
          <div className="grid size-10 shrink-0 place-items-center rounded-xl bg-navy-900 text-white sm:hidden" aria-label="POS Modular">
            <LayoutGrid className="size-6" strokeWidth={2.2} />
          </div>
          <div className="min-w-0 leading-tight">
            <div className="truncate font-bold text-navy-900">{ses.sucursal.nombre}</div>
            <div className="truncate text-sm text-slate-500">{ses.terminal.nombre} · {ses.usuario.nombre}</div>
            <div className="mt-0.5 lg:hidden"><Semaforo compacto /></div>
          </div>
        </div>
        <div className="flex shrink-0 items-center gap-1 lg:gap-2">
          <div className="hidden lg:block"><Semaforo /></div>
          {[
            [ListOrdered, 'Ventas del turno', () => setModal('ventas')],
            [Lock, 'Cerrar caja', () => setModal('cierre')],
            [LogOut, 'Salir', onSalir, 'Sale sin cerrar la caja'],
          ].map(([Icono, texto, fn, titulo]) => (
            <button key={texto} onClick={fn} title={titulo || texto} aria-label={texto}
                    className="inline-flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-xl px-2 font-semibold text-slate-600 hover:bg-slate-100 lg:min-h-12 lg:px-4">
              <Icono className="size-5 shrink-0" strokeWidth={2.2} />
              <span className="hidden lg:inline">{texto}</span>
            </button>
          ))}
        </div>
      </header>

      <main className="min-h-0 flex-1 overflow-y-auto lg:grid lg:grid-cols-[minmax(0,1fr)_27rem] lg:overflow-hidden">
        <section className="flex flex-col gap-3 p-3 pb-28 sm:p-4 sm:pb-28 lg:min-h-0 lg:pb-4" aria-label="Catálogo">
          <div className="grid gap-3 md:grid-cols-[1fr_20rem]">
            <label className="relative">
              <Search className="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-slate-400" />
              <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Buscar por nombre, SKU o código"
                     className="h-12 w-full rounded-xl border-2 border-slate-200 bg-white pl-12 pr-4 outline-none focus:border-navy-500" />
            </label>
            <form onSubmit={leerCodigo} className="relative flex gap-2">
              <ScanBarcode className="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-navy-700" />
              <input ref={codigoRef} name="codigo" autoFocus={!TACTIL} autoComplete="off" enterKeyHint="enter" placeholder="Escanear código de barras"
                     aria-label="Lector de código de barras"
                     className="h-12 w-full min-w-0 rounded-xl border-2 border-dashed border-navy-300 bg-navy-50 pl-12 pr-4 outline-none focus:border-navy-600" />
              {TACTIL && (
                <button type="button" onClick={() => setModal('camara')} aria-label="Escanear con cámara" title="Escanear con cámara"
                        className="grid size-12 shrink-0 place-items-center rounded-xl bg-navy-900 text-white active:bg-navy-700">
                  <Camera className="size-6" />
                </button>
              )}
            </form>
          </div>
          <div className="scroll-thin -mx-3 flex items-center gap-2 overflow-x-auto px-3 pb-1 sm:mx-0 sm:flex-wrap sm:overflow-visible sm:px-0 sm:pb-0" role="tablist">
            <button type="button" role="switch" aria-checked={soloStock} onClick={alternarStock}
                    className="mr-1 flex min-h-11 shrink-0 items-center gap-2 whitespace-nowrap rounded-xl border-2 border-slate-200 bg-white px-3 text-sm font-semibold text-slate-700">
              <span className={`relative h-6 w-11 rounded-full transition ${soloStock ? 'bg-green-600' : 'bg-slate-300'}`}>
                <span className={`absolute top-0.5 size-5 rounded-full bg-white shadow transition-all ${soloStock ? 'left-[1.375rem]' : 'left-0.5'}`} />
              </span>
              Solo con stock
            </button>
            {[{ id_categoria: '', nombre: 'Todos' }, ...catsUsadas].map((c) => (
              <button key={c.id_categoria} role="tab" aria-selected={categoria === c.id_categoria} onClick={() => setCategoria(c.id_categoria)}
                      className={`min-h-11 shrink-0 whitespace-nowrap rounded-xl border-2 px-4 font-semibold ${categoria === c.id_categoria ? 'border-navy-900 bg-navy-900 text-white' : 'border-slate-200 bg-white text-slate-700'}`}>
                {c.nombre}
              </button>
            ))}
          </div>
          <div className="scroll-thin pb-2 lg:min-h-0 lg:flex-1 lg:overflow-y-auto">
            {!catalogo ? <div className="grid place-items-center py-16"><Spinner /></div>
              : visibles.length === 0 ? <Vacio>{catalogo.length ? (ocultos ? `Sin resultados con stock. Hay ${ocultos} producto(s) sin stock ocultos.` : 'Sin resultados.') : 'Esta sucursal no tiene productos cargados.'}</Vacio> : (
                <>
                {ocultos > 0 && <p className="mb-2 text-xs text-slate-500">{ocultos} producto(s) sin stock ocultos · el lector de códigos igual los encuentra</p>}
                <div className="grid grid-cols-2 gap-2.5 sm:gap-3 md:grid-cols-3 2xl:grid-cols-5">
                  {visibles.map((p) => {
                    const [tono, texto] = DISP[p.disponibilidad]
                    return (
                      <button key={p.id_producto} onClick={() => agregar({ id_producto: p.id_producto })} disabled={ocupado}
                              className={`relative flex flex-col justify-start overflow-hidden rounded-2xl border-2 bg-white text-left transition hover:shadow-md active:scale-[0.98] ${enCarro[p.id_producto] ? 'border-navy-600' : 'border-slate-200'}`}>
                        <Miniatura p={p} className="h-24 w-full sm:h-28" icono="size-12" />
                        {enCarro[p.id_producto] && <span className="absolute right-2 top-2 grid size-8 place-items-center rounded-full bg-navy-900 text-sm font-bold text-white">{enCarro[p.id_producto]}</span>}
                        <div className="space-y-1 p-2.5 sm:p-3">
                          <div className="line-clamp-2 min-h-10 text-[15px] font-semibold leading-snug">{p.nombre}</div>
                          <div className="text-xs text-slate-500">{p.sku}</div>
                          <div className="flex flex-wrap items-end justify-between gap-x-2 gap-y-1">
                            <div>
                              {/* La línea del precio normal se reserva siempre para que todas las tarjetas midan lo mismo. */}
                              <div className={`h-4 text-xs leading-4 text-slate-400 ${p.precio_evento !== null ? 'line-through' : 'invisible'}`} aria-hidden={p.precio_evento === null}>
                                {p.precio_evento !== null ? pesos(p.precio_normal) : '\u00a0'}
                              </div>
                              <div className="text-lg font-bold text-navy-900">{pesos(p.precio)}</div>
                            </div>
                            <span title={`${texto}: ${p.stock}`} aria-label={`${texto}: ${p.stock} unidades`}>
                              <Badge tone={tono} className="tabular-nums max-sm:min-w-9 max-sm:justify-center max-sm:text-sm">
                                <span className="sm:hidden" aria-hidden="true">{p.stock}</span>
                                <span className="hidden sm:inline" aria-hidden="true">{texto} · {p.stock}</span>
                              </Badge>
                            </span>
                          </div>
                        </div>
                      </button>
                    )
                  })}
                </div>
                </>
              )}
          </div>
        </section>

        <aside className={`${verCarro ? 'fixed inset-0 z-40 flex' : 'hidden'} min-h-0 flex-col bg-white lg:static lg:z-auto lg:flex lg:border-l lg:border-slate-200`} aria-label="Venta actual">
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2 lg:px-5 lg:py-3">
            <h2 className="flex items-center gap-2 text-xl font-bold text-navy-900"><ShoppingCart className="size-6" /> Venta actual</h2>
            <div className="flex items-center gap-2">
              {venta?.estado === 'abierta' && <span className="text-sm text-slate-500">{venta.numero}</span>}
              <button onClick={() => setVerCarro(false)} className="grid size-11 place-items-center rounded-xl text-slate-600 hover:bg-slate-100 lg:hidden" aria-label="Volver al catálogo">
                <X className="size-6" />
              </button>
            </div>
          </div>
          <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-4 lg:px-5">
            {lineas.length === 0 ? <Vacio>Escanee o toque un producto para agregarlo.</Vacio> : (
              <ul className="divide-y divide-slate-100">
                {lineas.map((d) => (
                  <li key={d.id_producto} className="py-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="min-w-0">
                        <div className="font-semibold leading-snug">{d.nombre}</div>
                        <button onClick={() => { setLineaPrecio(d); setModal('precio') }}
                                className="mt-0.5 inline-flex items-center gap-1 text-sm text-navy-700 hover:underline" title="Cambiar precio">
                          {d.descuento_unitario > 0 && <span className="text-slate-400 line-through">{pesos(d.precio_lista)}</span>}
                          {pesos(d.precio_unitario)} c/u <Pencil className="size-3.5" />
                        </button>
                        {d.descuento_unitario > 0 && <Badge tone="info" className="ml-2">Descuento autorizado</Badge>}
                      </div>
                      <button onClick={() => quitar(d.id_producto)} className="grid size-10 place-items-center rounded-lg text-red-600 hover:bg-red-50" aria-label={`Quitar ${d.nombre}`}><Trash2 className="size-5" /></button>
                    </div>
                    <div className="mt-2 flex items-center justify-between">
                      <QtyControl qty={d.cantidad} max={99} onDec={() => cantidad(d.id_producto, d.cantidad - 1)} onInc={() => cantidad(d.id_producto, d.cantidad + 1)} />
                      <span className="text-lg font-bold tabular-nums">{pesos(d.subtotal)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="space-y-2 border-t border-slate-200 bg-slate-50 p-4 pb-[max(1rem,env(safe-area-inset-bottom))] lg:p-5">
            {venta?.descuento > 0 && (
              <div className="flex justify-between text-sm text-slate-600"><span>Descuentos</span><span className="tabular-nums">−{pesos(venta.descuento)}</span></div>
            )}
            <div className="flex items-end justify-between">
              <span className="text-lg font-semibold">Total</span>
              <span className="text-4xl font-extrabold tabular-nums text-navy-900">{pesos(total)}</span>
            </div>
            <Button variant="success" size="xl" className="w-full" disabled={!lineas.length || ocupado} onClick={() => setModal('pago')}>Cobrar</Button>
            <Button variant="outlineDanger" className="w-full" disabled={!lineas.length || ocupado} onClick={cancelar}>Cancelar venta</Button>
          </div>
        </aside>
      </main>

      {/* Barra inferior en móvil: resume la venta y abre el panel. */}
      {!verCarro && (
        <div className="fixed inset-x-0 bottom-0 z-30 border-t border-slate-200 bg-white p-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] shadow-[0_-4px_16px_rgba(15,23,42,0.08)] lg:hidden">
          <button onClick={() => setVerCarro(true)} aria-label="Ver venta actual"
                  className={`flex min-h-14 w-full items-center justify-between gap-3 rounded-2xl px-4 text-left ${lineas.length ? 'bg-navy-900 text-white' : 'bg-slate-100 text-slate-500'}`}>
            <span className="flex items-center gap-3">
              <span className="relative">
                <ShoppingCart className="size-6" />
                {unidades > 0 && <span className="absolute -right-2.5 -top-2 grid min-w-5 place-items-center rounded-full bg-green-500 px-1 text-xs font-bold text-white">{unidades}</span>}
              </span>
              <span className="font-semibold">{lineas.length ? 'Ver venta' : 'Venta vacía'}</span>
            </span>
            <span className="flex items-center gap-2">
              <span className="text-xl font-extrabold tabular-nums">{pesos(total)}</span>
              <ChevronUp className="size-5" />
            </span>
          </button>
        </div>
      )}

      {modal === 'precio' && lineaPrecio && (
        <ModalPrecio venta={venta} linea={lineaPrecio} onCerrar={() => { setModal(null); enfocarLector() }}
                     onOk={(v) => { setVenta(v); setModal(null); toast('Precio actualizado'); enfocarLector() }} />
      )}
      {modal === 'pago' && (
        <ModalPago venta={venta} onCerrar={() => { setModal(null); enfocarLector() }}
                   onPagada={(v) => { setModal(null); setVerCarro(false); setPagada(v) }} />
      )}
      {modal === 'ventas' && <VentasTurno toast={toast} onCerrar={() => { setModal(null); enfocarLector() }} />}
      {modal === 'camara' && <EscanerCamara onCodigo={async (codigo) => {
        const v = await agregar({ codigo })
        if (!v) return null
        const p = catalogo?.find((x) => x.codigo_barras === codigo || x.sku === codigo)
        return `${p?.nombre || codigo} agregado · Total ${pesos(v.total)}`
      }} onCerrar={() => setModal(null)} />}
      {modal === 'cierre' && <CierreCaja onCerrar={() => { setModal(null); enfocarLector() }} onCerrada={onCerrada} />}
    </div>
  )
}
