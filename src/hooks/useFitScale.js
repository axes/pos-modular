import { useEffect, useState } from 'react'

// Escala un lienzo de tamaño fijo (p. ej. tótem 540×960) para que quepa en la ventana.
export function useFitScale(w, h, padX = 16, padY = 16) {
  const calc = () => Math.min(1, (window.innerWidth - padX) / w, (window.innerHeight - padY) / h)
  const [scale, setScale] = useState(calc)
  useEffect(() => {
    const on = () => setScale(calc())
    window.addEventListener('resize', on)
    return () => window.removeEventListener('resize', on)
  }, [])
  return scale
}
