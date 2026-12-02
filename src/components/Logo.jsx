import { LayoutGrid } from 'lucide-react'

export default function Logo({ size = 'md', light = false, showSlogan = false }) {
  const box = size === 'lg' ? 'size-16 rounded-2xl' : 'size-10 rounded-xl'
  const icon = size === 'lg' ? 'size-9' : 'size-6'
  const text = size === 'lg' ? 'text-4xl' : 'text-xl'
  return (
    <div className="flex items-center gap-3">
      <div className={`${box} grid place-items-center ${light ? 'bg-white text-navy-900' : 'bg-navy-900 text-white'}`}>
        <LayoutGrid className={icon} strokeWidth={2.2} />
      </div>
      <div className="leading-tight">
        <div className={`${text} font-bold tracking-tight ${light ? 'text-white' : 'text-navy-900'}`}>POS Modular</div>
        {showSlogan && (
          <div className={`${size === 'lg' ? 'text-base' : 'text-xs'} ${light ? 'text-navy-200' : 'text-slate-500'}`}>
            Ventas simples, gestión inteligente
          </div>
        )}
      </div>
    </div>
  )
}
