import { useEffect, useRef, useState } from 'react'
import { Delete } from 'lucide-react'
import Logo from '../../components/Logo'
import Button from '../../components/Button'
import { api, pref } from '../api'
import { Alerta, Input } from '../ui'

const TECLAS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', 'borrar']

export default function LoginPin({ onOk }) {
  const [usuario, setUsuario] = useState(() => pref.get('ultimo_cajero', ''))
  const [pin, setPin] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)
  const pinRef = useRef(null)

  const enviar = async (p = pin) => {
    if (!usuario.trim() || p.length !== 4 || enviando) return
    setEnviando(true)
    setError(null)
    try {
      const r = await api('caja', '/auth/caja/login', { method: 'POST', body: { username: usuario.trim(), pin: p } })
      pref.set('ultimo_cajero', usuario.trim())
      onOk(r.token)
    } catch (e) {
      setError(e.message)
      setPin('')
    } finally {
      setEnviando(false)
    }
  }

  const tecla = (t) => {
    if (t === 'borrar') return setPin((p) => p.slice(0, -1))
    if (!t || pin.length >= 4) return
    const nuevo = pin + t
    setPin(nuevo)
    if (nuevo.length === 4) enviar(nuevo)
  }

  useEffect(() => { if (usuario) pinRef.current?.focus() }, []) // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <div className="flex min-h-full flex-col items-center justify-center bg-slate-100 p-5">
      <div className="w-full max-w-sm space-y-6">
        <div className="flex justify-center"><Logo size="lg" showSlogan /></div>
        <div className="space-y-4 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <h1 className="text-center text-xl font-bold text-navy-900">Ingreso de cajero</h1>
          <Input placeholder="Usuario" value={usuario} autoComplete="username" autoCapitalize="none"
                 onChange={(e) => setUsuario(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && pinRef.current?.focus()} />
          <input ref={pinRef} value={pin} inputMode="numeric" autoComplete="off" aria-label="PIN de 4 dígitos"
                 className="sr-only" maxLength={4}
                 onChange={(e) => { const v = e.target.value.replace(/\D/g, '').slice(0, 4); setPin(v); if (v.length === 4) enviar(v) }} />
          <button type="button" onClick={() => pinRef.current?.focus()} className="flex w-full justify-center gap-4 py-2" aria-label="PIN">
            {[0, 1, 2, 3].map((i) => (
              <span key={i} className={`size-5 rounded-full border-2 ${i < pin.length ? 'border-navy-900 bg-navy-900' : 'border-slate-300'}`} />
            ))}
          </button>
          <div className="grid grid-cols-3 gap-2">
            {TECLAS.map((t, i) => (
              <button key={i} type="button" disabled={!t || enviando} onClick={() => tecla(t)}
                      className={`h-16 rounded-xl text-2xl font-bold ${t ? 'bg-slate-100 text-navy-900 hover:bg-navy-50 active:bg-navy-100' : 'invisible'}`}
                      aria-label={t === 'borrar' ? 'Borrar' : t}>
                {t === 'borrar' ? <Delete className="mx-auto size-7" /> : t}
              </button>
            ))}
          </div>
          <Alerta tono="error">{error}</Alerta>
          <Button size="lg" className="w-full" disabled={pin.length !== 4 || !usuario || enviando} onClick={() => enviar()}>
            {enviando ? 'Ingresando…' : 'Ingresar'}
          </Button>
        </div>
        <p className="text-center text-sm text-slate-500">
          ¿Administrador? <a className="font-semibold text-navy-700 underline" href="/admin">Ir a administración</a>
        </p>
      </div>
    </div>
  )
}
