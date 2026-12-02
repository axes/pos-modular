import { Minus, Plus } from 'lucide-react'

export default function QtyControl({ qty, onDec, onInc, big = false, max = 9 }) {
  const b = big ? 'size-14' : 'size-11'
  const btn = `${b} grid place-items-center rounded-xl border-2 border-navy-200 bg-white text-navy-900 hover:bg-navy-50 active:bg-navy-100 disabled:opacity-40`
  return (
    <div className="inline-flex items-center gap-2">
      <button className={btn} onClick={onDec} aria-label="Disminuir cantidad">
        <Minus className={big ? 'size-6' : 'size-5'} strokeWidth={2.4} />
      </button>
      <span className={`${big ? 'w-9 text-2xl' : 'w-7 text-lg'} text-center font-bold tabular-nums`}>{qty}</span>
      <button className={btn} onClick={onInc} disabled={qty >= max} aria-label="Aumentar cantidad">
        <Plus className={big ? 'size-6' : 'size-5'} strokeWidth={2.4} />
      </button>
    </div>
  )
}
