import { useState } from 'react'
import LoginScreen from './screens/LoginScreen'
import CashierScreen from './screens/cashier/CashierScreen'
import KioskScreen from './screens/kiosk/KioskScreen'
import AdminScreen from './screens/admin/AdminScreen'
import { SEED_SALES, FIRST_OP_NUMBER } from './data/operations'

// Atajos para capturas de evidencia: /?view=cashier-cart, cashier-payment, cashier-result,
// kiosk, kiosk-catalog, kiosk-cart, admin ...
const view = new URLSearchParams(window.location.search).get('view') || 'login'
const modeFromView = (v) => (v.startsWith('cashier') ? 'cashier' : v.startsWith('kiosk') ? 'kiosk' : v === 'admin' ? 'admin' : 'login')

export default function DemoApp() {
  const [mode, setMode] = useState(modeFromView(view))
  const [preset, setPreset] = useState(view)
  const [sales, setSales] = useState(SEED_SALES)

  // Las ventas simuladas viven solo en memoria y alimentan el panel administrativo.
  const addSale = (s) => setSales((prev) => [s, ...prev])
  const nextOpNumber = FIRST_OP_NUMBER + (sales.length - SEED_SALES.length)

  const go = (m) => { setPreset(m); setMode(m) }
  const nav = { mode, onMode: go, onExit: () => go('login') }
  const key = `${mode}:${preset}`

  if (mode === 'cashier') return <CashierScreen key={key} nav={nav} preset={preset} nextOpNumber={nextOpNumber} onSale={addSale} />
  if (mode === 'kiosk') return <KioskScreen key={key} nav={nav} preset={preset} nextOpNumber={nextOpNumber} onSale={addSale} />
  if (mode === 'admin') return <AdminScreen key={key} nav={nav} sales={sales} />
  return <LoginScreen onSelect={go} />
}
