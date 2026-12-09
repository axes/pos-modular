// Componentes compartidos por la caja y la administración.
import { useCallback, useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, Info, Loader2, X, XCircle } from 'lucide-react'
import { ICONS } from '../lib/icons'
import { api } from './api'

export function Spinner({ className = 'size-8' }) {
  return <Loader2 className={`animate-spin text-navy-700 ${className}`} />
}

export function Campo({ label, ayuda, error, children, className = '' }) {
  return (
    <label className={`block ${className}`}>
      <span className="mb-1 block text-sm font-semibold text-slate-700">{label}</span>
      {children}
      {ayuda && !error && <span className="mt-1 block text-xs text-slate-500">{ayuda}</span>}
      {error && <span className="mt-1 block text-xs font-medium text-red-600">{error}</span>}
    </label>
  )
}

const BASE = 'w-full rounded-xl border-2 border-slate-200 bg-white px-3.5 text-base outline-none focus:border-navy-500 disabled:bg-slate-100'

export function Input({ className = '', ...p }) {
  return <input className={`${BASE} h-12 ${className}`} {...p} />
}

export function Select({ className = '', children, ...p }) {
  return <select className={`${BASE} h-12 ${className}`} {...p}>{children}</select>
}

export function Textarea({ className = '', ...p }) {
  return <textarea className={`${BASE} min-h-20 py-2.5 ${className}`} {...p} />
}

const TONOS = {
  error: ['border-red-200 bg-red-50 text-red-800', XCircle],
  ok: ['border-green-200 bg-green-50 text-green-800', CheckCircle2],
  aviso: ['border-amber-200 bg-amber-50 text-amber-900', AlertTriangle],
  info: ['border-navy-200 bg-navy-50 text-navy-800', Info],
}

export function Alerta({ tono = 'info', children, className = '' }) {
  if (!children) return null
  const [cls, Icon] = TONOS[tono]
  return (
    <div className={`flex items-start gap-2.5 rounded-xl border px-4 py-3 text-sm ${cls} ${className}`} role={tono === 'error' ? 'alert' : 'status'}>
      <Icon className="mt-0.5 size-5 shrink-0" />
      <div className="min-w-0 flex-1 whitespace-pre-line">{children}</div>
    </div>
  )
}

// Avisos breves en una esquina.
export function useToasts() {
  const [items, setItems] = useState([])
  const quitar = useCallback((id) => setItems((xs) => xs.filter((x) => x.id !== id)), [])
  const mostrar = useCallback((texto, tono = 'ok', ms = 4500) => {
    const id = Math.random().toString(36).slice(2)
    setItems((xs) => [...xs, { id, texto, tono }])
    setTimeout(() => quitar(id), ms)
  }, [quitar])
  const vista = (
    <div className="pointer-events-none fixed right-4 top-16 z-[60] flex w-[min(28rem,calc(100vw-2rem))] flex-col gap-2">
      {items.map((t) => (
        <div key={t.id} className="pointer-events-auto relative shadow-lg">
          <Alerta tono={t.tono}>{t.texto}</Alerta>
          <button onClick={() => quitar(t.id)} className="absolute right-2 top-2 rounded p-1 text-slate-500 hover:bg-black/5" aria-label="Cerrar aviso"><X className="size-4" /></button>
        </div>
      ))}
    </div>
  )
  return [mostrar, vista]
}

// Carga de datos con estado.
export function useCarga(fn, deps = []) {
  const [estado, setEstado] = useState({ cargando: true, datos: null, error: null })
  const ref = useRef(fn)
  ref.current = fn
  const recargar = useCallback(async () => {
    setEstado((e) => ({ ...e, cargando: true, error: null }))
    try {
      const datos = await ref.current()
      setEstado({ cargando: false, datos, error: null })
      return datos
    } catch (e) {
      setEstado((s) => ({ ...s, cargando: false, error: e.message }))
    }
  }, [])
  useEffect(() => { recargar() }, deps) // eslint-disable-line react-hooks/exhaustive-deps
  return { ...estado, recargar }
}

const TINTES = ['#dce6f4', '#d9f0ec', '#e8e1f6', '#fcebcb', '#e2e8f0', '#fde2e1', '#e0f2fe']
function tinte(clave = '') {
  let h = 0
  for (const c of clave) h = (h * 31 + c.charCodeAt(0)) % 997
  return TINTES[h % TINTES.length]
}

export function Miniatura({ p, className = 'h-24 w-full', icono = 'size-10' }) {
  if (p.imagen_url) return <img src={p.imagen_url} alt={p.nombre} className={`${className} bg-white object-contain`} loading="lazy" />
  const Icon = ICONS[p.imagen_ref] || ICONS.Box
  return (
    <div className={`grid place-items-center text-slate-600 ${className}`} style={{ background: tinte(p.id_categoria || p.sku) }} role="img" aria-label={p.nombre}>
      <Icon className={icono} strokeWidth={1.6} />
    </div>
  )
}

const COLOR = { ok: 'bg-green-500', sin_conexion: 'bg-red-500', simulado: 'bg-amber-400', externo: 'bg-slate-400' }
const NOMBRE = { internet: 'Internet', blueline: 'Blueline', softland: 'Softland', transbank: 'Transbank' }

// Semáforo de conexiones (internet, Blueline, Softland). Se actualiza cada 30 s.
export function Semaforo({ area = 'caja', compacto = false }) {
  const [estado, setEstado] = useState(null)
  useEffect(() => {
    let vivo = true
    const leer = () => api(area, '/estado/conexiones').then((d) => vivo && setEstado(d)).catch(() => vivo && setEstado(null))
    leer()
    const t = setInterval(leer, 30000)
    return () => { vivo = false; clearInterval(t) }
  }, [area])
  if (!estado) return <span className="text-xs text-slate-400">Conexiones…</span>
  return (
    <div className="flex items-center gap-3" aria-label="Estado de conexiones">
      {['internet', 'blueline', 'softland'].map((k) => (
        <span key={k} className="flex items-center gap-1.5 text-xs font-medium text-slate-600" title={`${NOMBRE[k]}: ${estado[k].estado}${estado[k].detalle ? ' — ' + estado[k].detalle : ''}`}>
          <span className={`size-2.5 rounded-full ${COLOR[estado[k].estado] || 'bg-slate-300'}`} />
          {!compacto && NOMBRE[k]}
        </span>
      ))}
    </div>
  )
}

export function Vacio({ children }) {
  return <p className="py-10 text-center text-sm text-slate-500">{children}</p>
}
