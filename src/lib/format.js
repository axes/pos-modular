const clp = new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 })
export const formatCLP = (n) => clp.format(n)
export const opId = (n) => `SIM-${String(n).padStart(6, '0')}`
export const nowHHMM = () =>
  new Date().toLocaleTimeString('es-CL', { hour: '2-digit', minute: '2-digit', hour12: false })
