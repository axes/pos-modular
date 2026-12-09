import { useEffect, useState } from 'react'
import DemoApp from './DemoApp'
import CajaApp from './pos/caja/CajaApp'
import AdminApp from './pos/admin/AdminApp'
import { Spinner } from './pos/ui'

// Si hay backend (servidor POS) se usa la aplicación real; si no (p. ej. Vercel), el prototipo de demostración.
async function hayBackend() {
  if (new URLSearchParams(window.location.search).has('demo')) return false
  try {
    const ctrl = new AbortController()
    const t = setTimeout(() => ctrl.abort(), 3000)
    const r = await fetch('/health', { signal: ctrl.signal, headers: { Accept: 'application/json' } })
    clearTimeout(t)
    if (!r.ok) return false
    const d = await r.json()
    return d?.estado === 'ok'
  } catch {
    return false
  }
}

export default function App() {
  const [modo, setModo] = useState('cargando')
  useEffect(() => {
    hayBackend().then((ok) => setModo(ok ? 'real' : 'demo'))
  }, [])

  if (modo === 'cargando') return <div className="grid h-full place-items-center"><Spinner /></div>
  if (modo === 'demo') return <DemoApp />
  return window.location.pathname.startsWith('/admin') ? <AdminApp /> : <CajaApp />
}
