import { useState } from 'react'
import { CheckCircle2, CircleAlert, CircleDashed, Clock, FileText, Mail, MinusCircle, RotateCw, Server } from 'lucide-react'
import Button from '../components/Button'
import { api, fechaHora } from './api'
import { Input } from './ui'

// Estado de los tres pasos posteriores al pago (boleta → Softland → email) con reintento por paso
// o del flujo completo. El servidor no repite los pasos ya completados.
const PASOS = [
  ['boleta', 'Boleta (Blueline)', FileText],
  ['softland', 'Registro en Softland', Server],
  ['email', 'Email al cliente', Mail],
]

const ESTADOS = {
  ok: ['Correcto', 'text-green-700 bg-green-50 border-green-200', CheckCircle2],
  pendiente: ['Pendiente', 'text-amber-800 bg-amber-50 border-amber-200', Clock],
  en_proceso: ['Enviando…', 'text-navy-800 bg-navy-50 border-navy-200', CircleDashed],
  error: ['Error', 'text-red-700 bg-red-50 border-red-200', CircleAlert],
  revisar: ['Revisar en Softland', 'text-orange-800 bg-orange-50 border-orange-200', CircleAlert],
  no_aplica: ['No aplica', 'text-slate-500 bg-slate-50 border-slate-200', MinusCircle],
  no_solicitado: ['Sin generar', 'text-slate-500 bg-slate-50 border-slate-200', MinusCircle],
}

export default function PasosIntegracion({ venta, area, onVenta, toast, editarEmail = true }) {
  const base = area === 'admin' ? '/admin' : '/caja'
  const [ocupado, setOcupado] = useState(null)
  const [email, setEmail] = useState(venta.email_cliente || '')
  const [editando, setEditando] = useState(false)
  const integ = venta.integraciones
  if (!integ) return null

  const recargar = async () => onVenta(await api(area, `${base}/ventas/${venta.id_venta}`))
  const reintentar = async (paso) => {
    setOcupado(paso)
    try {
      const r = await api(area, `${base}/ventas/${venta.id_venta}/integraciones/reintentar?paso=${paso}`, { method: 'POST' })
      await recargar()
      const fallas = Object.entries(r.integraciones).filter(([, p]) => p.estado === 'error').length
      toast(fallas ? 'Aún hay pasos con error; quedan en cola para reintento automático.' : 'Integraciones al día.', fallas ? 'aviso' : 'ok')
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setOcupado(null)
    }
  }
  const guardarEmail = async () => {
    setOcupado('email')
    try {
      onVenta(await api(area, `${base}/ventas/${venta.id_venta}/email`, { method: 'POST', body: { email_cliente: email.trim() || null } }))
      setEditando(false)
      toast(email.trim() ? `Boleta enviada a ${email.trim()}` : 'Email quitado')
    } catch (e) {
      toast(e.message, 'error')
    } finally {
      setOcupado(null)
    }
  }

  const pendientes = PASOS.some(([k]) => ['error', 'pendiente'].includes(integ[k].estado))  // 'revisar' no se reintenta
  const emitida = integ.boleta.estado === 'ok'
  return (
    <div className="space-y-2" aria-label="Estado de las integraciones">
      <ul className="space-y-2">
        {PASOS.map(([k, titulo, Icono]) => {
          const p = integ[k]
          const [txt, cls, IcEstado] = ESTADOS[p.estado] || ESTADOS.pendiente
          const reintentable = ['error', 'pendiente'].includes(p.estado) && (k === 'boleta' || emitida)
          return (
            <li key={k} className={`rounded-xl border px-3 py-2.5 ${cls}`}>
              <div className="flex items-center justify-between gap-2">
                <span className="flex min-w-0 items-center gap-2 font-semibold text-slate-800">
                  <Icono className="size-5 shrink-0 text-slate-500" />
                  <span className="truncate">{titulo}</span>
                </span>
                <span className="flex shrink-0 items-center gap-2">
                  <span className="inline-flex items-center gap-1 text-sm font-semibold"><IcEstado className={`size-4 ${p.estado === 'en_proceso' ? 'animate-spin' : ''}`} />{txt}{p.simulado && p.estado === 'ok' ? ' (simulado)' : ''}</span>
                  {reintentable && (
                    <button onClick={() => reintentar(k)} disabled={!!ocupado} aria-label={`Reintentar ${titulo}`}
                            className="grid size-9 place-items-center rounded-lg border border-current/30 bg-white text-slate-700 hover:bg-slate-50 disabled:opacity-50">
                      <RotateCw className={`size-4 ${ocupado === k ? 'animate-spin' : ''}`} />
                    </button>
                  )}
                </span>
              </div>
              <div className="mt-0.5 space-y-0.5 pl-7 text-xs text-slate-600">
                {k === 'boleta' && p.folio && <div>Folio N° {p.folio}</div>}
                {k === 'softland' && p.nro_int && <div>N° interno Softland {p.nro_int}{p.base ? ` · base ${p.base}` : ''}</div>}
                {k === 'softland' && p.estado === 'error' && p.reintentable === false && (
                  <div className="font-semibold">No se reintenta solo: corrija el dato o la configuración y reintente.</div>
                )}
                {k === 'email' && p.destinatario && <div>{p.destinatario}</div>}
                {p.fecha && p.estado === 'ok' && <div>{fechaHora(p.fecha)}</div>}
                {p.intentos > 1 && <div>{p.intentos} intentos</div>}
                {p.ultimo_error && p.estado !== 'ok' && <div className="break-words text-red-700">{p.ultimo_error}</div>}
              </div>
            </li>
          )
        })}
      </ul>
      {pendientes && (
        <Button variant="outline" className="w-full" icon={RotateCw} disabled={!!ocupado} onClick={() => reintentar('todos')}>
          {ocupado === 'todos' ? 'Reintentando…' : 'Reintentar flujo completo'}
        </Button>
      )}
      {editarEmail && emitida && (editando ? (
        <div className="flex gap-2">
          <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="cliente@correo.cl" aria-label="Email del cliente" />
          <Button onClick={guardarEmail} disabled={!!ocupado}>Enviar</Button>
        </div>
      ) : (
        <button onClick={() => setEditando(true)} className="text-sm font-semibold text-navy-700 underline-offset-2 hover:underline">
          {venta.email_cliente ? 'Cambiar email o reenviar boleta' : 'Enviar boleta por email'}
        </button>
      ))}
    </div>
  )
}
