import { useEffect, useRef, useState } from 'react'
import { Camera, X } from 'lucide-react'
import Button from '../../components/Button'
import { Spinner } from '../ui'

// Formatos habituales en productos y etiquetas internas.
const FORMATOS = ['ean_13', 'ean_8', 'upc_a', 'upc_e', 'code_128', 'code_39', 'itf']
// Un código vuelve a agregarse solo si estuvo fuera de la vista este tiempo: mantener el producto
// frente a la cámara no suma unidades. Para otra unidad se retira y se vuelve a mostrar.
const AUSENCIA_PARA_RELEER = 1500

const camaraPosible = () => typeof navigator !== 'undefined' && !!navigator.mediaDevices?.getUserMedia

// Usa el lector nativo del navegador si existe (Chrome en Android). Si no (Safari en iPhone),
// carga un lector WebAssembly incluido en la aplicación, sin depender de internet.
async function crearDetector() {
  if ('BarcodeDetector' in window) {
    try {
      const soportados = await window.BarcodeDetector.getSupportedFormats()
      const formats = FORMATOS.filter((f) => soportados.includes(f))
      if (formats.length) return new window.BarcodeDetector({ formats })
    } catch { /* se usa el lector incluido */ }
  }
  const [{ BarcodeDetector, prepareZXingModule }, { default: wasmUrl }] = await Promise.all([
    import('barcode-detector/ponyfill'),
    import('zxing-wasm/reader/zxing_reader.wasm?url'),
  ])
  prepareZXingModule({ overrides: { locateFile: (ruta, prefijo) => (ruta.endsWith('.wasm') ? wasmUrl : prefijo + ruta) } })
  return new BarcodeDetector({ formats: FORMATOS })
}

function mensajeError(e) {
  if (!window.isSecureContext) return 'La cámara solo funciona con HTTPS. En la red local use el lector de códigos USB o Bluetooth, o abra la caja por HTTPS.'
  if (e?.name === 'NotAllowedError') return 'No se dio permiso para usar la cámara. Habilítelo en la configuración del navegador para este sitio.'
  if (e?.name === 'NotFoundError' || e?.name === 'OverconstrainedError') return 'No se encontró una cámara en este equipo.'
  return 'No se pudo iniciar la cámara.'
}

// Escaneo continuo: cada código leído se agrega a la venta y la cámara sigue abierta.
// onCodigo(codigo) devuelve el texto a mostrar si se agregó, o null si no.
export default function EscanerCamara({ onCodigo, onCerrar }) {
  const videoRef = useRef(null)
  const [estado, setEstado] = useState('iniciando') // iniciando | leyendo | error
  const [error, setError] = useState('')
  const [ultimo, setUltimo] = useState(null)
  const onCodigoRef = useRef(onCodigo)
  onCodigoRef.current = onCodigo

  useEffect(() => {
    let vivo = true
    let stream = null
    let timer = null
    const vistos = new Map() // código → última vez que apareció en un cuadro

    const iniciar = async () => {
      try {
        if (!window.isSecureContext || !camaraPosible()) throw new Error('inseguro')
        const [detector, s] = await Promise.all([
          crearDetector(),
          navigator.mediaDevices.getUserMedia({ video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false }),
        ])
        stream = s
        if (!vivo) return
        const video = videoRef.current
        video.srcObject = s
        await video.play()
        setEstado('leyendo')

        const ciclo = async () => {
          if (!vivo) return
          try {
            if (video.readyState >= 2) {
              const [r] = await detector.detect(video)
              const ahora = Date.now()
              const visto = r?.rawValue ? vistos.get(r.rawValue) : undefined
              if (r?.rawValue) vistos.set(r.rawValue, ahora)
              if (r?.rawValue && (visto === undefined || ahora - visto > AUSENCIA_PARA_RELEER)) {
                navigator.vibrate?.(80)
                const msg = await onCodigoRef.current(r.rawValue)
                if (vivo) setUltimo(msg ? { ok: true, texto: msg } : { ok: false, texto: `Código ${r.rawValue} no agregado` })
              }
            }
          } catch { /* cuadro ilegible: se intenta con el siguiente */ }
          timer = setTimeout(ciclo, 180)
        }
        ciclo()
      } catch (e) {
        if (!vivo) return
        setError(mensajeError(e))
        setEstado('error')
      }
    }
    iniciar()
    return () => {
      vivo = false
      clearTimeout(timer)
      stream?.getTracks().forEach((t) => t.stop())
    }
  }, [])

  return (
    <div className="fixed inset-0 z-50 flex flex-col bg-black" role="dialog" aria-modal="true" aria-label="Escanear con cámara">
      <div className="flex items-center justify-between px-4 py-3 text-white">
        <span className="flex items-center gap-2 font-semibold"><Camera className="size-5" /> Escanear con cámara</span>
        <button onClick={onCerrar} className="grid size-11 place-items-center rounded-xl hover:bg-white/10" aria-label="Cerrar cámara"><X className="size-6" /></button>
      </div>
      <div className="relative min-h-0 flex-1 overflow-hidden">
        <video ref={videoRef} muted playsInline className="absolute inset-0 size-full object-cover" />
        {estado === 'leyendo' && (
          <div className="pointer-events-none absolute inset-0 grid place-items-center">
            <div className="relative h-40 w-[80%] max-w-md rounded-2xl border-4 border-white/90 shadow-[0_0_0_100vmax_rgba(0,0,0,0.45)]">
              <div className="absolute inset-x-4 top-1/2 h-0.5 animate-pulse bg-red-500" />
            </div>
          </div>
        )}
        {estado === 'iniciando' && <div className="absolute inset-0 grid place-items-center text-white"><Spinner /></div>}
        {estado === 'error' && (
          <div className="absolute inset-0 grid place-items-center p-6">
            <p className="max-w-sm rounded-2xl bg-white p-5 text-center text-slate-700">{error}</p>
          </div>
        )}
      </div>
      <div className="space-y-3 bg-black p-4 pb-[max(1rem,env(safe-area-inset-bottom))] text-center text-white">
        {estado !== 'error' && <p className="text-sm text-white/80" aria-live="polite">
          {ultimo ? <span className={`font-semibold ${ultimo.ok ? 'text-green-400' : 'text-amber-300'}`}>{ultimo.texto}</span> : 'Apunte al código de barras del producto.'}
        </p>}
        <Button variant="outline" size="lg" className="w-full" onClick={onCerrar}>Listo</Button>
      </div>
    </div>
  )
}
