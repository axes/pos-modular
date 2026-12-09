import { useCallback, useEffect, useState } from 'react'
import { api, sesion } from '../api'
import { Spinner, useToasts } from '../ui'
import LoginPin from './LoginPin'
import Seleccion from './Seleccion'
import InicioCaja from './InicioCaja'
import PantallaVenta from './PantallaVenta'

// Flujo del cajero: PIN → sucursal y caja → inicio de caja (opcional) → ventas.
export default function CajaApp() {
  const [etapa, setEtapa] = useState('cargando')
  const [ses, setSes] = useState(null)
  const [toast, toasts] = useToasts()

  const resolver = useCallback(async () => {
    if (!sesion.get('caja')) return setEtapa('login')
    try {
      const s = await api('caja', '/caja/sesion')
      setSes(s)
      setEtapa(s.turno ? 'venta' : 'inicio')
    } catch (e) {
      if (e.status === 409) setEtapa('seleccion')
      else {
        sesion.set('caja', null)
        setEtapa('login')
      }
    }
  }, [])

  useEffect(() => { resolver() }, [resolver])
  useEffect(() => {
    const fn = (e) => {
      if (e.detail !== 'caja') return
      sesion.set('caja', null)
      setEtapa('login')
      toast('La sesión expiró. Ingrese nuevamente.', 'aviso')
    }
    window.addEventListener('pos:sesion-expirada', fn)
    return () => window.removeEventListener('pos:sesion-expirada', fn)
  }, [toast])

  const salir = () => {
    sesion.set('caja', null)
    setSes(null)
    setEtapa('login')
  }

  let vista
  if (etapa === 'cargando') vista = <div className="grid h-full place-items-center"><Spinner /></div>
  else if (etapa === 'login') vista = <LoginPin onOk={(t) => { sesion.set('caja', t); setEtapa('seleccion') }} />
  else if (etapa === 'seleccion') vista = <Seleccion onOk={(t) => { sesion.set('caja', t); resolver() }} onSalir={salir} />
  else if (etapa === 'inicio') vista = <InicioCaja ses={ses} onOk={resolver} onSalir={salir} />
  else vista = <PantallaVenta ses={ses} toast={toast} onSalir={salir} onCerrada={salir} />

  return (
    <>
      {vista}
      {toasts}
    </>
  )
}
