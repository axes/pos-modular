import { useState } from 'react'
import { Circle } from 'lucide-react'
import TopBar from '../../components/TopBar'
import Disclaimer from '../../components/Disclaimer'
import Button from '../../components/Button'
import Modal from '../../components/Modal'
import Badge from '../../components/Badge'
import ResultSummary from '../../components/ResultSummary'
import { useCart } from '../../hooks/useCart'
import { buildSale } from '../../lib/sales'
import { DEMO_CART, PRODUCTS_BY_ID } from '../../data/products'
import Catalog from './Catalog'
import CartPanel from './CartPanel'
import PaymentModal from './PaymentModal'

// view: 'cashier' | 'cashier-cart' | 'cashier-payment' | 'cashier-rejected' | 'cashier-result'
export default function CashierScreen({ nav, nextOpNumber, onSale, preset }) {
  const preloaded = preset && preset !== 'cashier'
  const cart = useCart(preloaded ? DEMO_CART : [])
  const [payOpen, setPayOpen] = useState(preset === 'cashier-payment' || preset === 'cashier-rejected')
  const [cancelOpen, setCancelOpen] = useState(false)
  const [sale, setSale] = useState(() =>
    preset === 'cashier-result'
      ? buildSale({ ...snapshot(DEMO_CART), opNumber: nextOpNumber, method: 'Tarjeta', source: 'Cajero' })
      : null,
  )

  const approve = (method) => {
    const s = buildSale({ lines: cart.lines, total: cart.total, count: cart.count, opNumber: nextOpNumber, method, source: 'Cajero' })
    onSale(s)
    setSale(s)
    setPayOpen(false)
    cart.clear()
  }
  const newSale = () => setSale(null)

  return (
    <div className="flex h-full flex-col bg-slate-50">
      <TopBar
        {...nav}
        extra={
          <Badge tone="success">
            <Circle className="size-2 fill-current" /> Caja 1 · Abierta (demo)
          </Badge>
        }
      />

      {sale ? (
        <main className="scroll-thin flex flex-1 items-start justify-center overflow-y-auto p-6">
          <div className="w-full max-w-xl space-y-5 py-2">
            <ResultSummary sale={sale} />
            <Button variant="success" size="xl" className="w-full" onClick={newSale}>
              Nueva venta
            </Button>
          </div>
        </main>
      ) : (
        <main className="grid min-h-0 flex-1 grid-rows-[minmax(0,1fr)] lg:grid-cols-[minmax(0,1fr)_26rem] max-lg:flex max-lg:flex-col max-lg:overflow-y-auto">
          <Catalog cart={cart} />
          <CartPanel cart={cart} onPay={() => setPayOpen(true)} onCancel={() => setCancelOpen(true)} />
        </main>
      )}

      <footer className="border-t border-slate-200 bg-white py-1.5">
        <Disclaimer />
      </footer>

      {payOpen && (
        <PaymentModal cart={cart} onApprove={approve} onBack={() => setPayOpen(false)} initialRejected={preset === 'cashier-rejected'} />
      )}
      {cancelOpen && (
        <Modal label="Cancelar venta" maxWidth="max-w-md">
          <div className="space-y-4 p-6">
            <h2 className="text-2xl font-bold text-slate-900">¿Cancelar la venta actual?</h2>
            <p className="text-slate-600">Se vaciará el carro de esta demostración. No se registra ninguna operación.</p>
            <div className="grid grid-cols-2 gap-3 pt-2">
              <Button variant="outline" size="lg" onClick={() => setCancelOpen(false)}>Volver</Button>
              <Button variant="danger" size="lg" onClick={() => { cart.clear(); setCancelOpen(false) }}>Cancelar venta</Button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  )
}

// Calcula líneas/total de un carro precargado (solo para la vista de resultado de ejemplo).
function snapshot(entries) {
  const lines = entries.map(([id, qty]) => ({ product: PRODUCTS_BY_ID[id], qty, total: PRODUCTS_BY_ID[id].price * qty }))
  return { lines, total: lines.reduce((s, l) => s + l.total, 0), count: lines.reduce((s, l) => s + l.qty, 0) }
}
