export default function Modal({ children, maxWidth = 'max-w-3xl', label }) {
  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-slate-900/55 p-4" role="dialog" aria-modal="true" aria-label={label}>
      <div className={`w-full ${maxWidth} max-h-[94vh] overflow-y-auto scroll-thin rounded-2xl bg-white shadow-2xl`}>{children}</div>
    </div>
  )
}
