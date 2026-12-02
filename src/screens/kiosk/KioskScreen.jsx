import { useState } from 'react'
import { LogOut, ArrowLeft, ShoppingCart, Hand, CircleX, CreditCard, Banknote, Plus, X, Search, ListChecks, Wallet } from 'lucide-react'
import { ModeSwitch } from '../../components/TopBar'
import Logo from '../../components/Logo'
import Badge from '../../components/Badge'
import Button from '../../components/Button'
import Disclaimer from '../../components/Disclaimer'
import ProductImage from '../../components/ProductImage'
import QtyControl from '../../components/QtyControl'
import ResultSummary from '../../components/ResultSummary'
import { SimulationNotice } from '../cashier/PaymentModal'
import { useCart } from '../../hooks/useCart'
import { useFitScale } from '../../hooks/useFitScale'
import { buildSale } from '../../lib/sales'
import { formatCLP } from '../../lib/format'
import { AVAILABILITY, CATEGORIES, DEMO_CART, PRODUCTS, PRODUCTS_BY_ID } from '../../data/products'
import { ICONS } from '../../lib/icons'

const W = 540
const H = 960

const STEP_TITLES = {
  categories: 'Categorías',
  products: 'Elige productos',
  cart: 'Tu carrito',
  confirm: 'Confirmar compra',
  payment: 'Pago',
}

// preset: 'kiosk' | 'kiosk-catalog' | 'kiosk-cart' | ...
const initialStep = (preset) =>
  ({ 'kiosk-catalog': 'products', 'kiosk-cart': 'cart', 'kiosk-confirm': 'confirm', 'kiosk-payment': 'payment', 'kiosk-result': 'result' }[preset] || 'welcome')

export default function KioskScreen({ nav, nextOpNumber, onSale, preset }) {
  const scale = useFitScale(W, H, 24, 110)
  const preloaded = preset && preset !== 'kiosk' && preset !== 'kiosk-catalog'
  const cart = useCart(preloaded ? DEMO_CART : [])
  const [step, setStep] = useState(initialStep(preset))
  const [category, setCategory] = useState('todos')
  const [rejected, setRejected] = useState(false)
  const [sale, setSale] = useState(() => {
    if (preset !== 'kiosk-result') return null
    const lines = DEMO_CART.map(([id, qty]) => ({ product: PRODUCTS_BY_ID[id], qty, total: PRODUCTS_BY_ID[id].price * qty }))
    return buildSale({ lines, total: lines.reduce((s, l) => s + l.total, 0), count: lines.reduce((s, l) => s + l.qty, 0), opNumber: nextOpNumber, method: 'Tarjeta', source: 'Tótem' })
  })

  const reset = () => { cart.clear(); setSale(null); setRejected(false); setCategory('todos'); setStep('welcome') }
  const approve = (method) => {
    const s = buildSale({ lines: cart.lines, total: cart.total, count: cart.count, opNumber: nextOpNumber, method, source: 'Tótem' })
    onSale(s); setSale(s); cart.clear(); setStep('result')
  }
  const goCategory = (id) => { setCategory(id); setStep('products') }
  const back = { products: 'categories', cart: 'products', confirm: 'cart', payment: 'confirm' }[step]

  return (
    <div className="flex h-full flex-col items-center bg-slate-200">
      <div className="flex w-full flex-wrap items-center justify-between gap-3 bg-white px-4 py-2.5 shadow-sm">
        <Logo />
        <div className="flex items-center gap-3">
          <Badge tone="info" className="max-md:hidden">Vista de tótem · demostración</Badge>
          <ModeSwitch mode={nav.mode} onMode={nav.onMode} />
          <button onClick={nav.onExit} className="rounded-lg px-3 py-2 text-sm font-semibold text-slate-600 hover:bg-slate-100" aria-label="Salir"><LogOut className="size-4 sm:hidden" /><span className="max-sm:hidden">Salir</span></button>
        </div>
      </div>

      <div className="flex flex-1 items-center justify-center" style={{ width: W * scale, height: H * scale + 8 }}>
        <div style={{ width: W * scale, height: H * scale }}>
          <div
            className="flex origin-top-left flex-col overflow-hidden rounded-[2rem] border-[10px] border-navy-900 bg-white shadow-2xl"
            style={{ width: W, height: H, transform: `scale(${scale})` }}
          >
            {step === 'welcome' ? (
              <Welcome onStart={() => setStep('categories')} />
            ) : step === 'result' ? (
              <Result sale={sale} onDone={reset} />
            ) : (
              <>
                <header className="flex items-center gap-3 border-b border-slate-200 px-5 py-4">
                  {back ? (
                    <button onClick={() => setStep(back)} className="grid size-14 place-items-center rounded-xl border-2 border-navy-200 text-navy-900 active:bg-navy-50" aria-label="Volver">
                      <ArrowLeft className="size-7" />
                    </button>
                  ) : <span className="size-14" />}
                  <h1 className="flex-1 text-3xl font-extrabold text-navy-900">{STEP_TITLES[step]}</h1>
                  <button onClick={reset} className="flex h-14 items-center gap-1.5 rounded-xl px-4 text-lg font-semibold text-red-600 active:bg-red-50">
                    <X className="size-6" /> Cancelar
                  </button>
                </header>

                <div className="flex min-h-0 flex-1 flex-col">
                  {step === 'categories' && <Categories cart={cart} onPick={goCategory} />}
                  {step === 'products' && <Products cart={cart} category={category} setCategory={setCategory} />}
                  {step === 'cart' && <CartStep cart={cart} />}
                  {step === 'confirm' && <Confirm cart={cart} />}
                  {step === 'payment' && <Payment cart={cart} rejected={rejected} setRejected={setRejected} onApprove={approve} />}
                </div>

                <BottomBar step={step} cart={cart} setStep={setStep} />
              </>
            )}
            <div className="border-t border-slate-100 bg-white py-2">
              <Disclaimer text="Prototipo académico — Sin operaciones reales" className="text-sm" />
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

function Welcome({ onStart }) {
  return (
    <div className="flex flex-1 flex-col items-center justify-between bg-navy-900 px-8 pb-10 pt-16 text-white">
      <Logo size="lg" light />
      <div className="text-center">
        <h1 className="text-5xl font-extrabold leading-tight">¡Bienvenido/a!</h1>
        <p className="mt-3 text-2xl text-navy-200">Ventas simples, gestión inteligente</p>
        <div className="mt-10 grid grid-cols-3 gap-4 text-center">
          {[{ icon: Search, t: '1. Elige' }, { icon: ListChecks, t: '2. Revisa' }, { icon: Wallet, t: '3. Paga' }].map(({ icon: Icon, t }) => (
            <div key={t} className="rounded-2xl bg-navy-800 px-2 py-5">
              <Icon className="mx-auto size-10 text-navy-200" strokeWidth={1.6} />
              <div className="mt-2 text-xl font-semibold">{t}</div>
            </div>
          ))}
        </div>
      </div>
      <div className="w-full space-y-4">
        <button onClick={onStart} className="flex h-24 w-full items-center justify-center gap-3 rounded-3xl bg-green-600 text-3xl font-extrabold text-white active:bg-green-700">
          <Hand className="size-9" /> Toca para comenzar
        </button>
        <p className="text-center text-sm text-navy-200">Demostración visual · no se realizan cobros</p>
      </div>
    </div>
  )
}

function Categories({ cart, onPick }) {
  return (
    <div className="scroll-thin flex-1 overflow-y-auto p-5">
      <p className="mb-4 text-2xl font-semibold text-slate-700">¿Qué buscas hoy?</p>
      <div className="grid grid-cols-2 gap-4">
        {CATEGORIES.map((c) => {
          const Icon = ICONS[c.icon]
          const n = PRODUCTS.filter((p) => p.category === c.id).length
          return (
            <button key={c.id} onClick={() => onPick(c.id)} className="flex h-52 flex-col items-center justify-center gap-3 rounded-3xl border-2 border-transparent active:scale-[0.98]" style={{ background: c.tint, color: c.ink }}>
              <Icon className="size-20" strokeWidth={1.5} />
              <span className="text-3xl font-extrabold">{c.name}</span>
              <span className="text-lg font-medium opacity-80">{n} productos</span>
            </button>
          )
        })}
        <button onClick={() => onPick('todos')} className="flex h-52 flex-col items-center justify-center gap-3 rounded-3xl bg-navy-900 text-white active:scale-[0.98]">
          <ShoppingCart className="size-20" strokeWidth={1.5} />
          <span className="text-3xl font-extrabold">Ver todo</span>
          <span className="text-lg text-navy-200">{PRODUCTS.length} productos</span>
        </button>
      </div>
    </div>
  )
}

function Products({ cart, category, setCategory }) {
  const list = PRODUCTS.filter((p) => category === 'todos' || p.category === category)
  return (
    <>
      <div className="scroll-thin flex shrink-0 gap-2 overflow-x-auto px-5 py-3">
        {[{ id: 'todos', name: 'Todos' }, ...CATEGORIES].map((c) => (
          <button key={c.id} onClick={() => setCategory(c.id)} className={`h-14 shrink-0 rounded-2xl border-2 px-6 text-xl font-bold ${category === c.id ? 'border-navy-900 bg-navy-900 text-white' : 'border-slate-200 bg-white text-slate-700'}`}>
            {c.name}
          </button>
        ))}
      </div>
      <div className="scroll-thin flex-1 overflow-y-auto px-5 pb-4">
        <div className="grid grid-cols-2 gap-4">
          {list.map((p) => {
            const q = cart.qtyOf(p.id)
            const out = p.availability === 'agotado'
            const av = AVAILABILITY[p.availability]
            return (
              <div key={p.id} className={`overflow-hidden rounded-3xl border-2 bg-white ${q ? 'border-navy-600' : 'border-slate-200'} ${out ? 'opacity-55' : ''}`}>
                <ProductImage product={p} className="h-36 w-full" iconSize="size-20" />
                <div className="space-y-1 p-3.5">
                  <div className="line-clamp-2 h-[3.4rem] text-xl font-bold leading-snug">{p.name}</div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-2xl font-extrabold text-navy-900">{formatCLP(p.price)}</span>
                  </div>
                  <Badge tone={av.tone}>{av.label}</Badge>
                  <div className="pt-2">
                    {q > 0 ? (
                      <div className="flex justify-center"><QtyControl big qty={q} onDec={() => cart.dec(p.id)} onInc={() => cart.inc(p.id)} /></div>
                    ) : (
                      <button disabled={out} onClick={() => cart.add(p)} className="flex h-14 w-full items-center justify-center gap-2 rounded-2xl bg-navy-900 text-xl font-bold text-white active:bg-navy-700 disabled:bg-slate-300">
                        <Plus className="size-6" /> {out ? 'Agotado' : 'Agregar'}
                      </button>
                    )}
                  </div>
                </div>
              </div>
            )
          })}
        </div>
      </div>
    </>
  )
}

function CartStep({ cart }) {
  if (!cart.lines.length) return <Empty />
  return (
    <ul className="scroll-thin flex-1 divide-y divide-slate-100 overflow-y-auto px-5">
      {cart.lines.map(({ product, qty, total }) => (
        <li key={product.id} className="flex items-center gap-4 py-4">
          <ProductImage product={product} className="size-24 shrink-0 rounded-2xl" iconSize="size-12" />
          <div className="min-w-0 flex-1">
            <div className="text-xl font-bold leading-tight">{product.name}</div>
            <div className="mb-2 text-base text-slate-500">{formatCLP(product.price)} c/u</div>
            <QtyControl big qty={qty} onDec={() => cart.dec(product.id)} onInc={() => cart.inc(product.id)} />
          </div>
          <div className="text-right">
            <div className="text-2xl font-extrabold tabular-nums">{formatCLP(total)}</div>
            <button onClick={() => cart.remove(product.id)} className="mt-2 text-base font-semibold text-red-600">Quitar</button>
          </div>
        </li>
      ))}
    </ul>
  )
}

function Empty() {
  return (
    <div className="grid flex-1 place-items-center text-center text-slate-400">
      <div><ShoppingCart className="mx-auto mb-3 size-20" strokeWidth={1.3} /><p className="text-2xl font-semibold">Tu carrito está vacío</p></div>
    </div>
  )
}

function Confirm({ cart }) {
  return (
    <div className="scroll-thin flex flex-1 flex-col gap-4 overflow-y-auto p-5">
      <p className="text-xl text-slate-600">Revisa que todo esté correcto antes de pagar.</p>
      <ul className="divide-y divide-slate-100 rounded-2xl border-2 border-slate-200">
        {cart.lines.map(({ product, qty, total }) => (
          <li key={product.id} className="flex justify-between gap-3 px-4 py-3 text-xl">
            <span className="min-w-0 truncate">{qty} × {product.name}</span>
            <span className="font-bold tabular-nums">{formatCLP(total)}</span>
          </li>
        ))}
      </ul>
      <div className="flex items-end justify-between rounded-2xl bg-navy-50 px-5 py-4">
        <span className="text-2xl font-bold text-navy-900">Total</span>
        <span className="text-5xl font-extrabold tabular-nums text-navy-900">{formatCLP(cart.total)}</span>
      </div>
    </div>
  )
}

function Payment({ cart, rejected, setRejected, onApprove }) {
  const [method, setMethod] = useState('Tarjeta')
  if (rejected)
    return (
      <div className="flex flex-1 flex-col items-center justify-center gap-5 p-8 text-center">
        <CircleX className="size-28 text-red-600" strokeWidth={1.4} />
        <h2 className="text-4xl font-extrabold text-red-700">Pago simulado rechazado</h2>
        <p className="text-xl text-slate-600">Motivo ficticio: tarjeta rechazada. No se realizó ningún cargo.</p>
        <Button variant="primary" size="xl" className="w-full" onClick={() => setRejected(false)}>Intentar de nuevo</Button>
      </div>
    )
  return (
    <div className="scroll-thin flex flex-1 flex-col gap-5 overflow-y-auto p-5">
      <div className="flex items-end justify-between rounded-2xl bg-navy-50 px-5 py-4">
        <span className="text-2xl font-bold text-navy-900">Total a pagar</span>
        <span className="text-5xl font-extrabold tabular-nums text-navy-900">{formatCLP(cart.total)}</span>
      </div>
      <SimulationNotice />
      <div className="grid grid-cols-2 gap-4">
        {[{ id: 'Tarjeta', icon: CreditCard }, { id: 'Efectivo', icon: Banknote }].map(({ id, icon: Icon }) => (
          <button key={id} onClick={() => setMethod(id)} className={`flex h-32 flex-col items-center justify-center gap-2 rounded-3xl border-2 text-2xl font-bold ${method === id ? 'border-navy-900 bg-navy-50 text-navy-900' : 'border-slate-200 text-slate-600'}`}>
            <Icon className="size-10" /> {id}
          </button>
        ))}
      </div>
      <div className="mt-auto space-y-3">
        <Button variant="success" size="xl" className="w-full" onClick={() => onApprove(method)}>Simular pago aprobado</Button>
        <Button variant="outlineDanger" size="lg" className="w-full" onClick={() => setRejected(true)}>Simular pago rechazado</Button>
      </div>
    </div>
  )
}

function Result({ sale, onDone }) {
  return (
    <div className="flex flex-1 flex-col justify-between gap-4 overflow-y-auto p-6">
      <ResultSummary sale={sale} compact />
      <Button variant="success" size="xl" className="w-full shrink-0" onClick={onDone}>Finalizar</Button>
    </div>
  )
}

function BottomBar({ step, cart, setStep }) {
  if (step === 'payment') return null
  const empty = cart.count === 0
  const cfg = {
    categories: { label: 'Ver carrito', next: 'cart' },
    products: { label: 'Ver carrito', next: 'cart' },
    cart: { label: 'Continuar', next: 'confirm' },
    confirm: { label: 'Confirmar y pagar', next: 'payment', success: true },
  }[step]
  return (
    <div className="space-y-3 border-t border-slate-200 bg-slate-50 p-5">
      {step === 'cart' && !empty && (
        <div className="flex items-end justify-between">
          <span className="text-2xl font-bold">Total</span>
          <span className="text-4xl font-extrabold tabular-nums text-navy-900">{formatCLP(cart.total)}</span>
        </div>
      )}
      <div className="flex gap-3">
        {step === 'cart' && (
          <Button variant="outline" size="xl" className="flex-1" onClick={() => setStep('products')}>Seguir comprando</Button>
        )}
        <button
          disabled={empty}
          onClick={() => setStep(cfg.next)}
          className={`flex h-20 flex-1 items-center justify-center gap-3 rounded-2xl text-2xl font-extrabold text-white disabled:bg-slate-300 ${cfg.success ? 'bg-green-600 active:bg-green-700' : 'bg-navy-900 active:bg-navy-700'}`}
        >
          {(step === 'categories' || step === 'products') && <ShoppingCart className="size-7" />}
          {cfg.label}
          {(step === 'categories' || step === 'products') && !empty && (
            <span className="rounded-full bg-white px-3 py-0.5 text-lg text-navy-900">{cart.count} · {formatCLP(cart.total)}</span>
          )}
        </button>
      </div>
    </div>
  )
}
