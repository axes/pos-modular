import { ShoppingCart, Trash2 } from 'lucide-react'
import Button from '../../components/Button'
import ProductImage from '../../components/ProductImage'
import QtyControl from '../../components/QtyControl'
import { formatCLP } from '../../lib/format'

export default function CartPanel({ cart, onPay, onCancel }) {
  const empty = cart.lines.length === 0
  return (
    <aside className="flex min-h-0 flex-col max-lg:flex-none border-t border-slate-200 bg-white lg:border-l lg:border-t-0" aria-label="Venta actual">
      <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
        <h2 className="flex items-center gap-2 text-xl font-bold text-navy-900">
          <ShoppingCart className="size-6" /> Venta actual
        </h2>
        <span className="rounded-full bg-navy-50 px-3 py-1 text-sm font-semibold text-navy-700">
          {cart.count} {cart.count === 1 ? 'unidad' : 'unidades'}
        </span>
      </div>

      <div className="scroll-thin min-h-0 flex-1 overflow-y-auto px-5 max-lg:flex-none max-lg:overflow-visible">
        {empty ? (
          <div className="grid h-full min-h-48 place-items-center text-center text-slate-400">
            <div>
              <ShoppingCart className="mx-auto mb-3 size-12" strokeWidth={1.4} />
              <p className="font-medium">La venta está vacía</p>
              <p className="text-sm">Toca un producto del catálogo para agregarlo</p>
            </div>
          </div>
        ) : (
          <ul className="divide-y divide-slate-100">
            {cart.lines.map(({ product, qty, total }) => (
              <li key={product.id} className="flex items-center gap-3 py-3">
                <ProductImage product={product} className="size-14 shrink-0 rounded-xl" iconSize="size-7" />
                <div className="min-w-0 flex-1">
                  <div className="truncate font-semibold text-slate-900">{product.name}</div>
                  <div className="text-sm text-slate-500">{formatCLP(product.price)} c/u</div>
                  <div className="mt-2">
                    <QtyControl qty={qty} onDec={() => cart.dec(product.id)} onInc={() => cart.inc(product.id)} />
                  </div>
                </div>
                <div className="flex h-full flex-col items-end justify-between gap-6">
                  <button
                    onClick={() => cart.remove(product.id)}
                    className="grid size-10 place-items-center rounded-lg text-red-600 hover:bg-red-50"
                    aria-label={`Eliminar ${product.name}`}
                  >
                    <Trash2 className="size-5" />
                  </button>
                  <span className="text-lg font-bold tabular-nums">{formatCLP(total)}</span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      <div className="space-y-3 border-t border-slate-200 bg-slate-50 p-5">
        <div className="flex justify-between text-slate-600">
          <span>Subtotal</span>
          <span className="font-semibold tabular-nums">{formatCLP(cart.total)}</span>
        </div>
        <div className="flex items-end justify-between">
          <span className="text-lg font-semibold text-slate-900">Total</span>
          <span className="text-4xl font-extrabold tabular-nums text-navy-900">{formatCLP(cart.total)}</span>
        </div>
        <Button variant="success" size="xl" className="w-full" disabled={empty} onClick={onPay}>
          Cobrar
        </Button>
        <Button variant="outlineDanger" size="md" className="w-full" disabled={empty} onClick={onCancel}>
          Cancelar venta
        </Button>
      </div>
    </aside>
  )
}
