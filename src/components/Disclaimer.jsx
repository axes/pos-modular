import { ShieldAlert } from 'lucide-react'

export default function Disclaimer({ text = 'Prototipo académico — Sin operaciones reales', dark = false, className = '' }) {
  return (
    <div className={`flex items-center justify-center gap-1.5 text-xs ${dark ? 'text-navy-200' : 'text-slate-400'} ${className}`}>
      <ShieldAlert className="size-3.5" />
      <span>{text}</span>
    </div>
  )
}
