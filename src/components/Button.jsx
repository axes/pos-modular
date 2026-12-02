const VARIANTS = {
  primary: 'bg-navy-900 text-white hover:bg-navy-800 active:bg-navy-700 disabled:bg-slate-300',
  success: 'bg-green-600 text-white hover:bg-green-700 active:bg-green-800 disabled:bg-slate-300',
  danger: 'bg-red-600 text-white hover:bg-red-700 active:bg-red-800 disabled:bg-slate-300',
  outline: 'bg-white text-navy-900 border-2 border-navy-200 hover:bg-navy-50 active:bg-navy-100',
  outlineDanger: 'bg-white text-red-700 border-2 border-red-200 hover:bg-red-50 active:bg-red-100',
  ghost: 'bg-transparent text-slate-600 hover:bg-slate-100',
}
const SIZES = {
  md: 'min-h-12 px-5 text-base rounded-xl',
  lg: 'min-h-14 px-6 text-lg rounded-xl',
  xl: 'min-h-16 px-8 text-xl rounded-2xl',
}

export default function Button({ variant = 'primary', size = 'md', icon: Icon, className = '', children, ...rest }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 font-semibold transition-colors select-none ${VARIANTS[variant]} ${SIZES[size]} ${className}`}
      {...rest}
    >
      {Icon && <Icon className="size-5 shrink-0" strokeWidth={2.2} />}
      {children}
    </button>
  )
}
