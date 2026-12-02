import { useMemo, useState } from 'react'
import { PRODUCTS_BY_ID } from '../data/products'

const MAX_QTY = 9

// Estado local del carro. Sin persistencia ni lógica comercial.
export function useCart(initial = []) {
  const [qty, setQty] = useState(() => Object.fromEntries(initial))

  const api = useMemo(() => {
    const lines = Object.entries(qty).map(([id, q]) => {
      const product = PRODUCTS_BY_ID[id]
      return { product, qty: q, total: product.price * q }
    })
    const total = lines.reduce((s, l) => s + l.total, 0)
    const count = lines.reduce((s, l) => s + l.qty, 0)
    return { lines, total, count }
  }, [qty])

  const add = (product) => {
    if (product.availability === 'agotado') return
    setQty((q) => ({ ...q, [product.id]: Math.min(MAX_QTY, (q[product.id] || 0) + 1) }))
  }
  const inc = (id) => setQty((q) => ({ ...q, [id]: Math.min(MAX_QTY, (q[id] || 0) + 1) }))
  const dec = (id) =>
    setQty((q) => {
      const next = { ...q, [id]: (q[id] || 0) - 1 }
      if (next[id] <= 0) delete next[id]
      return next
    })
  const remove = (id) =>
    setQty((q) => {
      const next = { ...q }
      delete next[id]
      return next
    })
  const clear = () => setQty({})
  const qtyOf = (id) => qty[id] || 0

  return { ...api, add, inc, dec, remove, clear, qtyOf, MAX_QTY }
}
