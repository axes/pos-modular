import { useState } from 'react'
import { Banknote, CircleX, CreditCard, Info } from 'lucide-react'
import Button from '../../components/Button'
import Modal from '../../components/Modal'
import { formatCLP } from '../../lib/format'

export function SimulationNotice({ compact = false }) {
  return (
    <div className={`flex items-start gap-3 rounded-xl border border-navy-200 bg-navy-50 ${compact ? 'p-3 text-sm' : 'p-4'} text-navy-800`}>
      <Info className="mt-0.5 size-5 shrink-0" />
      <p>
        <strong>Simulación.</strong> No se conecta con Transbank ni se procesa ningún pago real.
      </p>
    </div>
  )
}

export default function PaymentModal({ cart, onApprove, onBack, initialRejected = false }) {
  const [method, setMethod] = useState('Tarjeta')
  const [rejected, setRejected] = useState(initialRejected)

  return (
    <Modal label="Cobro simulado" maxWidth="max-w-4xl">
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
        <h2 className="text-2xl font-bold text-navy-900">Cobro simulado</h2>
        <span className="rounded-full border border-navy-200 bg-navy-50 px-3 py-1 text-xs font-bold uppercase tracking-wide text-navy-700">
          Simulación
        </span>
      </div>

      <div className="grid gap-6 p-6 md:grid-cols-[1.1fr_1fr]">
        <div>
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-500">Resumen de la venta</h3>
          <ul className="scroll-thin max-h-72 divide-y divide-slate-100 overflow-y-auto rounded-xl border border-slate-200">
            {cart.lines.map(({ product, qty, total }) => (
              <li key={product.id} className="flex items-center justify-between gap-3 px-4 py-3">
                <div className="min-w-0">
                  <div className="truncate font-medium">{product.name}</div>
                  <div className="text-sm text-slate-500">{qty} × {formatCLP(product.price)}</div>
                </div>
                <span className="font-semibold tabular-nums">{formatCLP(total)}</span>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex items-end justify-between">
            <span className="text-lg font-semibold">Total a pagar</span>
            <span className="text-4xl font-extrabold tabular-nums text-navy-900">{formatCLP(cart.total)}</span>
          </div>
        </div>

        <div className="space-y-4">
          {rejected ? (
            <div className="rounded-2xl border-2 border-red-200 bg-red-50 p-5 text-center">
              <CircleX className="mx-auto mb-2 size-14 text-red-600" strokeWidth={1.6} />
              <h3 className="text-xl font-bold text-red-700">Pago simulado rechazado</h3>
              <p className="mt-1 text-sm text-red-700/90">Motivo ficticio: tarjeta rechazada por el emisor. No se realizó ningún cargo.</p>
              <div className="mt-5 space-y-2">
                <Button variant="primary" size="lg" className="w-full" onClick={() => setRejected(false)}>
                  Volver al cobro
                </Button>
                <Button variant="outline" className="w-full" onClick={onBack}>
                  Volver a la venta
                </Button>
              </div>
            </div>
          ) : (
            <>
              <SimulationNotice />
              <div>
                <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">Medio de pago</h3>
                <div className="grid grid-cols-2 gap-3">
                  {[
                    { id: 'Tarjeta', icon: CreditCard },
                    { id: 'Efectivo', icon: Banknote },
                  ].map(({ id, icon: Icon }) => (
                    <button
                      key={id}
                      onClick={() => setMethod(id)}
                      aria-pressed={method === id}
                      className={`flex h-20 flex-col items-center justify-center gap-1 rounded-xl border-2 font-semibold transition-colors ${
                        method === id ? 'border-navy-900 bg-navy-50 text-navy-900' : 'border-slate-200 text-slate-600 hover:border-navy-200'
                      }`}
                    >
                      <Icon className="size-7" />
                      {id}
                    </button>
                  ))}
                </div>
              </div>
              <div className="space-y-2 pt-1">
                <Button variant="success" size="lg" className="w-full" onClick={() => onApprove(method)}>
                  Simular pago aprobado
                </Button>
                <Button variant="outlineDanger" size="lg" className="w-full" onClick={() => setRejected(true)}>
                  Simular pago rechazado
                </Button>
                <Button variant="ghost" className="w-full" onClick={onBack}>
                  Volver a la venta
                </Button>
              </div>
            </>
          )}
        </div>
      </div>
    </Modal>
  )
}
