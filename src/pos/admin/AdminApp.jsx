import { useCallback, useEffect, useState } from 'react'
import { BarChart3, Boxes, KeyRound, LogOut, MapPin, Package, Receipt, Users } from 'lucide-react'
import Logo from '../../components/Logo'
import Button from '../../components/Button'
import Modal from '../../components/Modal'
import { api, fechaHora, pref, sesion } from '../api'
import { Alerta, Campo, Input, Semaforo, Spinner, useToasts } from '../ui'
import Informe from './Informe'
import Sucursales from './Sucursales'
import Stock from './Stock'
import Productos from './Productos'
import Usuarios from './Usuarios'
import Ventas from './Ventas'

const SECCIONES = [
  ['informe', 'Informe del evento', BarChart3, Informe],
  ['sucursales', 'Sucursales y cajas', MapPin, Sucursales],
  ['stock', 'Surtido y stock', Boxes, Stock],
  ['productos', 'Productos', Package, Productos],
  ['ventas', 'Ventas e integraciones', Receipt, Ventas],
  ['usuarios', 'Usuarios', Users, Usuarios],
]

const seccionDeRuta = () => window.location.pathname.split('/')[2] || 'informe'

function Login({ onOk }) {
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const enviar = async (e) => {
    e.preventDefault()
    setEnviando(true)
    setError(null)
    try {
      onOk((await api('admin', '/auth/admin/login', { method: 'POST', body: { username: u.trim(), password: p } })).token)
    } catch (err) {
      setError(err.message)
      setEnviando(false)
    }
  }
  return (
    <div className="flex min-h-full items-center justify-center bg-slate-100 p-5">
      <form onSubmit={enviar} className="w-full max-w-sm space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
        <Logo />
        <h1 className="text-xl font-bold text-navy-900">Administración</h1>
        <Campo label="Usuario"><Input autoFocus autoComplete="username" autoCapitalize="none" value={u} onChange={(e) => setU(e.target.value)} /></Campo>
        <Campo label="Contraseña"><Input type="password" autoComplete="current-password" value={p} onChange={(e) => setP(e.target.value)} /></Campo>
        <Alerta tono="error">{error}</Alerta>
        <Button type="submit" size="lg" className="w-full" disabled={!u || !p || enviando}>Ingresar</Button>
        <p className="text-center text-sm"><a className="text-navy-700 underline" href="/">Ir a la caja</a></p>
      </form>
    </div>
  )
}

function ModalPin({ yo, onCerrar, onOk }) {
  const [pin, setPin] = useState('')
  const [horas, setHoras] = useState('24')
  const [error, setError] = useState(null)
  const guardar = async () => {
    setError(null)
    try {
      onOk(await api('admin', '/admin/yo/pin-autorizacion', { method: 'POST', body: { pin, horas: Number(horas) } }))
    } catch (e) {
      setError(e.message)
    }
  }
  const vigente = yo.pin_autorizacion_vence && new Date(yo.pin_autorizacion_vence) > new Date()
  return (
    <Modal label="PIN de autorización" maxWidth="max-w-md">
      <div className="space-y-4 p-6">
        <h2 className="text-xl font-bold text-navy-900">PIN de autorización de descuentos</h2>
        <p className="text-sm text-slate-600">Los cajeros lo usan junto a su usuario ({yo.username}) para autorizar descuentos adicionales. Vence y debe rotarse; no puede repetir el anterior.</p>
        <Alerta tono={vigente ? 'ok' : 'aviso'}>{vigente ? `Vigente hasta ${fechaHora(yo.pin_autorizacion_vence)}` : 'No tiene un PIN vigente.'}</Alerta>
        <div className="grid grid-cols-2 gap-3">
          <Campo label="Nuevo PIN (4 a 6 dígitos)"><Input type="password" inputMode="numeric" value={pin} maxLength={6} onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))} /></Campo>
          <Campo label="Vigencia (horas)"><Input inputMode="numeric" value={horas} onChange={(e) => setHoras(e.target.value.replace(/\D/g, ''))} /></Campo>
        </div>
        <Alerta tono="error">{error}</Alerta>
        <div className="grid grid-cols-2 gap-3">
          <Button variant="outline" onClick={onCerrar}>Cerrar</Button>
          <Button disabled={pin.length < 4 || !horas} onClick={guardar}>Guardar PIN</Button>
        </div>
      </div>
    </Modal>
  )
}

export default function AdminApp() {
  const [yo, setYo] = useState(null)
  const [estado, setEstado] = useState('cargando')
  const [seccion, setSeccion] = useState(seccionDeRuta)
  const [sucursal, setSucursalState] = useState(() => pref.get('admin_sucursal'))
  const [sucursales, setSucursales] = useState([])
  const [pinAbierto, setPinAbierto] = useState(false)
  const [toast, toasts] = useToasts()

  const setSucursal = (id) => { setSucursalState(id); pref.set('admin_sucursal', id) }
  const cargarSucursales = useCallback(async () => {
    const ss = await api('admin', '/admin/sucursales')
    setSucursales(ss)
    if (!ss.some((s) => s.id_sucursal === pref.get('admin_sucursal')) && ss.length) setSucursal(ss[0].id_sucursal)
    return ss
  }, [])

  const iniciar = useCallback(async () => {
    if (!sesion.get('admin')) return setEstado('login')
    try {
      setYo(await api('admin', '/admin/yo'))
      await cargarSucursales()
      setEstado('ok')
    } catch {
      sesion.set('admin', null)
      setEstado('login')
    }
  }, [cargarSucursales])

  useEffect(() => { iniciar() }, [iniciar])
  useEffect(() => {
    const fn = (e) => { if (e.detail === 'admin') { sesion.set('admin', null); setEstado('login') } }
    const pop = () => setSeccion(seccionDeRuta())
    window.addEventListener('pos:sesion-expirada', fn)
    window.addEventListener('popstate', pop)
    return () => { window.removeEventListener('pos:sesion-expirada', fn); window.removeEventListener('popstate', pop) }
  }, [])

  const ir = (s) => { window.history.pushState({}, '', `/admin/${s}`); setSeccion(s) }
  const salir = () => { sesion.set('admin', null); setEstado('login') }

  if (estado === 'cargando') return <div className="grid h-full place-items-center"><Spinner /></div>
  if (estado === 'login') return <Login onOk={(t) => { sesion.set('admin', t); iniciar() }} />

  const [, , , Vista] = SECCIONES.find(([id]) => id === seccion) || SECCIONES[0]
  const pinVigente = yo.pin_autorizacion_vence && new Date(yo.pin_autorizacion_vence) > new Date()

  return (
    <div className="flex h-full flex-col bg-slate-50">
      <header className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 py-2.5">
        <div className="flex items-center gap-3"><Logo /><span className="rounded-lg bg-navy-900 px-2 py-1 text-xs font-bold uppercase tracking-wide text-white">Admin</span></div>
        <div className="flex flex-wrap items-center gap-2">
          <Semaforo area="admin" />
          <Button variant={pinVigente ? 'ghost' : 'outlineDanger'} icon={KeyRound} onClick={() => setPinAbierto(true)}>
            {pinVigente ? 'PIN de autorización' : 'Definir PIN de autorización'}
          </Button>
          <span className="text-sm text-slate-600">{yo.nombre}</span>
          <Button variant="ghost" icon={LogOut} onClick={salir}>Salir</Button>
        </div>
      </header>
      <div className="flex min-h-0 flex-1 max-md:flex-col">
        <nav className="flex shrink-0 gap-1 border-r border-slate-200 bg-white p-3 md:w-60 md:flex-col max-md:overflow-x-auto max-md:border-b">
          {SECCIONES.map(([id, nombre, Icon]) => (
            <button key={id} onClick={() => ir(id)}
                    className={`flex items-center gap-2.5 whitespace-nowrap rounded-xl px-3 py-2.5 text-left text-sm font-semibold ${seccion === id ? 'bg-navy-900 text-white' : 'text-slate-700 hover:bg-slate-100'}`}>
              <Icon className="size-5" />{nombre}
            </button>
          ))}
        </nav>
        <main className="scroll-thin min-w-0 flex-1 overflow-y-auto p-4 sm:p-6">
          <Vista toast={toast} sucursal={sucursal} setSucursal={setSucursal} sucursales={sucursales} recargarSucursales={cargarSucursales} yo={yo} />
        </main>
      </div>
      {pinAbierto && <ModalPin yo={yo} onCerrar={() => setPinAbierto(false)} onOk={(u) => { setYo(u); setPinAbierto(false); toast('PIN de autorización actualizado') }} />}
      {toasts}
    </div>
  )
}
