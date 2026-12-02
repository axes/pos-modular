import { useState } from 'react'
import { Search, ScanBarcode, Check, X } from 'lucide-react'
import { AVAILABILITY, CATEGORIES, PRODUCTS } from '../../data/products'
import Badge from '../../components/Badge'
import ProductImage from '../../components/ProductImage'
import { formatCLP } from '../../lib/format'

export default function Catalog({ cart }) {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('todos')
  const [code, setCode] = useState('')
  const [scanMsg, setScanMsg] = useState(null)

  const q = query.trim().toLowerCase()
  const visible = PRODUCTS.filter(
    (p) =>
      (category === 'todos' || p.category === category) &&
      (!q || p.name.toLowerCase().includes(q) || p.sku.toLowerCase().includes(q)),
  )

  const submitCode = (e) => {
    e.preventDefault()
    const found = PRODUCTS.find((p) => p.sku.toLowerCase() === code.trim().toLowerCase())
    if (!found) setScanMsg({ ok: false, text: 'Código no encontrado en el catálogo ficticio' })
    else if (found.availability === 'agotado') setScanMsg({ ok: false, text: `${found.name}: agotado` })
    else {
      cart.add(found)
      setScanMsg({ ok: true, text: `Agregado: ${found.name}` })
    }
    setCode('')
  }

  return (
    <section className="flex min-h-0 flex-1 flex-col gap-4 p-4 sm:p-5 max-lg:flex-none" aria-label="Catálogo de productos">
      <div className="grid gap-3 md:grid-cols-[1fr_20rem]">
        <label className="relative block">
          <Search className="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-slate-400" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Buscar producto o SKU"
            className="h-14 w-full rounded-xl border-2 border-slate-200 bg-white pl-12 pr-4 text-base outline-none focus:border-navy-500"
          />
        </label>
        <form onSubmit={submitCode} className="relative">
          <ScanBarcode className="pointer-events-none absolute left-4 top-1/2 size-5 -translate-y-1/2 text-navy-700" />
          <input
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Código de barras (simulado)"
            className="h-14 w-full rounded-xl border-2 border-dashed border-navy-200 bg-navy-50 pl-12 pr-4 text-base outline-none focus:border-navy-500"
            aria-label="Campo de lectura de código de barras simulado"
          />
        </form>
      </div>
      {scanMsg && (
        <div className={`-mt-2 flex items-center gap-1.5 text-sm font-medium ${scanMsg.ok ? 'text-green-700' : 'text-red-700'}`}>
          {scanMsg.ok ? <Check className="size-4" /> : <X className="size-4" />}
          {scanMsg.text}
        </div>
      )}

      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Categorías">
        {[{ id: 'todos', name: 'Todos' }, ...CATEGORIES].map((c) => {
          const active = category === c.id
          return (
            <button
              key={c.id}
              role="tab"
              aria-selected={active}
              onClick={() => setCategory(c.id)}
              className={`min-h-12 rounded-xl border-2 px-5 text-base font-semibold transition-colors ${
                active ? 'border-navy-900 bg-navy-900 text-white' : 'border-slate-200 bg-white text-slate-700 hover:border-navy-200'
              }`}
            >
              {c.name}
            </button>
          )
        })}
      </div>

      <div className="scroll-thin -mx-1 min-h-0 flex-1 overflow-y-auto px-1 pb-2 max-lg:flex-none max-lg:overflow-visible">
        {visible.length === 0 ? (
          <p className="py-16 text-center text-slate-500">Sin resultados para la búsqueda.</p>
        ) : (
          <div className="grid grid-cols-2 gap-3 md:grid-cols-3 2xl:grid-cols-4">
            {visible.map((p) => {
              const inCart = cart.qtyOf(p.id)
              const out = p.availability === 'agotado'
              const av = AVAILABILITY[p.availability]
              return (
                <button
                  key={p.id}
                  onClick={() => cart.add(p)}
                  disabled={out}
                  className={`group relative overflow-hidden rounded-2xl border-2 bg-white text-left transition-all ${
                    inCart ? 'border-navy-600 shadow-md' : 'border-slate-200 hover:border-navy-300 hover:shadow-md'
                  } ${out ? 'opacity-55' : 'active:scale-[0.98]'}`}
                >
                  <ProductImage product={p} className="h-28 w-full" iconSize="size-14" />
                  {inCart > 0 && (
                    <span className="absolute right-2 top-2 grid size-8 place-items-center rounded-full bg-navy-900 text-sm font-bold text-white">
                      {inCart}
                    </span>
                  )}
                  <div className="space-y-1 p-3">
                    <div className="line-clamp-2 min-h-[2.5rem] text-[15px] font-semibold leading-snug text-slate-900">{p.name}</div>
                    <div className="text-xs text-slate-500">SKU {p.sku}</div>
                    <div className="flex items-center justify-between gap-2 pt-1">
                      <span className="text-lg font-bold text-navy-900">{formatCLP(p.price)}</span>
                      <Badge tone={av.tone}>{av.label}</Badge>
                    </div>
                  </div>
                </button>
              )
            })}
          </div>
        )}
      </div>
    </section>
  )
}
