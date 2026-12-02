import { CATEGORY_BY_ID } from '../data/products'
import { ICONS } from '../lib/icons'

// Imagen referencial ficticia: ilustración plana por categoría (sin imágenes externas).
export default function ProductImage({ product, className = '', iconSize = 'size-12' }) {
  const cat = CATEGORY_BY_ID[product.category]
  const Icon = ICONS[product.icon]
  return (
    <div
      className={`relative overflow-hidden grid place-items-center ${className}`}
      style={{ background: cat.tint, color: cat.ink }}
      aria-label={`Imagen referencial de ${product.name}`}
      role="img"
    >
      <span className="absolute -left-4 -top-4 size-20 rounded-full opacity-[0.12]" style={{ background: cat.ink }} />
      <span className="absolute -right-3 -bottom-5 size-24 rounded-full opacity-[0.10]" style={{ background: cat.ink }} />
      <span className="absolute right-4 top-3 size-3 rotate-45 opacity-25" style={{ background: cat.ink }} />
      <Icon className={`relative ${iconSize}`} strokeWidth={1.6} />
    </div>
  )
}
