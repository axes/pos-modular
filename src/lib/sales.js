import { nowHHMM, opId } from './format'

// Construye el registro ficticio de una venta simulada (solo en memoria).
export function buildSale({ lines, total, count, opNumber, method, source, status = 'Aprobado' }) {
  return {
    id: opId(opNumber),
    time: nowHHMM(),
    source,
    method,
    items: count,
    total,
    status,
    lines: lines.map((l) => ({ name: l.product.name, qty: l.qty, total: l.total })),
  }
}
