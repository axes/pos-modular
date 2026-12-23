// Cliente de la API del servidor POS. Cada área (caja / admin) guarda su propia sesión en este navegador.
const CLAVES = { caja: 'pos_token_caja', admin: 'pos_token_admin' }

export const sesion = {
  get(area) {
    try { return localStorage.getItem(CLAVES[area]) } catch { return null }
  },
  set(area, token) {
    try { token ? localStorage.setItem(CLAVES[area], token) : localStorage.removeItem(CLAVES[area]) } catch { /* sin almacenamiento */ }
  },
}

export const pref = {
  get(k, def = null) {
    try { const v = localStorage.getItem(`pos_pref_${k}`); return v === null ? def : JSON.parse(v) } catch { return def }
  },
  set(k, v) {
    try { localStorage.setItem(`pos_pref_${k}`, JSON.stringify(v)) } catch { /* sin almacenamiento */ }
  },
}

export class ApiError extends Error {
  constructor(status, detail) {
    super(detail)
    this.status = status
  }
}

function mensaje(data, status) {
  const d = data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) {
    return d.map((e) => {
      const campo = (e.loc || []).filter((x) => x !== 'body').join('.')
      const msg = (e.msg || '').replace(/^Value error, /, '')
      return campo ? `${campo}: ${msg}` : msg
    }).join(' · ')
  }
  return status >= 500 ? 'Error del servidor' : `Error ${status}`
}

export async function api(area, ruta, { method = 'GET', body, form, query } = {}) {
  const headers = { Accept: 'application/json' }
  const token = sesion.get(area)
  if (token) headers.Authorization = `Bearer ${token}`
  let cuerpo
  if (form) cuerpo = form
  else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    cuerpo = JSON.stringify(body)
  }
  let url = `/api/v1${ruta}`
  if (query) {
    const qs = new URLSearchParams(Object.entries(query).filter(([, v]) => v !== undefined && v !== null && v !== ''))
    if ([...qs].length) url += `?${qs}`
  }
  let r
  try {
    r = await fetch(url, { method, headers, body: cuerpo })
  } catch {
    throw new ApiError(0, 'No hay conexión con el servidor POS')
  }
  if (r.status === 401 && token) {
    window.dispatchEvent(new CustomEvent('pos:sesion-expirada', { detail: area }))
  }
  const tipo = r.headers.get('content-type') || ''
  const data = tipo.includes('json') ? await r.json() : null
  if (!r.ok) throw new ApiError(r.status, mensaje(data, r.status))
  return data
}

export async function descargar(area, ruta, nombre) {
  const r = await fetch(`/api/v1${ruta}`, { headers: { Authorization: `Bearer ${sesion.get(area)}` } })
  if (!r.ok) throw new ApiError(r.status, 'No se pudo descargar el archivo')
  const blob = await r.blob()
  const cd = r.headers.get('content-disposition') || ''
  const m = cd.match(/filename\*=UTF-8''([^;]+)/) || cd.match(/filename="([^"]+)"/)
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = m ? decodeURIComponent(m[1]) : nombre
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 2000)
}

// Abre un PDF protegido en otra pestaña. La pestaña se abre antes de pedir el archivo para que el
// navegador no la bloquee como ventana emergente; si igual se bloquea, se descarga.
export async function abrirPdf(area, ruta, nombre) {
  const w = window.open('', '_blank')
  try {
    const r = await fetch(`/api/v1${ruta}`, { headers: { Authorization: `Bearer ${sesion.get(area)}` } })
    if (!r.ok) {
      let detalle = 'No se pudo generar el PDF'
      try { detalle = (await r.json()).detail || detalle } catch { /* sin cuerpo */ }
      throw new ApiError(r.status, detalle)
    }
    const url = URL.createObjectURL(await r.blob())
    if (w) w.location.href = url
    else {
      const a = document.createElement('a')
      a.href = url
      a.download = nombre
      a.click()
    }
    setTimeout(() => URL.revokeObjectURL(url), 60000)
  } catch (e) {
    w?.close()
    throw e
  }
}

const clp = new Intl.NumberFormat('es-CL', { style: 'currency', currency: 'CLP', maximumFractionDigits: 0 })
export const pesos = (n) => (n === null || n === undefined ? '—' : clp.format(n))
const fh = new Intl.DateTimeFormat('es-CL', { dateStyle: 'short', timeStyle: 'short', timeZone: 'America/Santiago' })
export const fechaHora = (s) => (s ? fh.format(new Date(s)) : '—')
