import { Download, RefreshCw } from 'lucide-react'
import Button from '../../components/Button'
import Badge from '../../components/Badge'
import { api, descargar, fechaHora, pesos } from '../api'
import { Alerta, Spinner, useCarga } from '../ui'
import { Kpi, SelectorSucursal, Tabla, Tarjeta, Titulo } from './comunes'

export default function Informe({ sucursal, setSucursal, sucursales, toast }) {
  const { datos: r, cargando, error, recargar } = useCarga(
    () => (sucursal ? api('admin', `/admin/sucursales/${sucursal}/reporte`) : Promise.resolve(null)), [sucursal],
  )
  const exportar = () => descargar('admin', `/admin/sucursales/${sucursal}/reporte.xlsx`, 'informe.xlsx').catch((e) => toast(e.message, 'error'))
  const res = r?.resumen

  return (
    <>
      <Titulo accion={<>
        <SelectorSucursal sucursal={sucursal} setSucursal={setSucursal} sucursales={sucursales} />
        <Button variant="outline" icon={RefreshCw} onClick={recargar}>Actualizar</Button>
        <Button icon={Download} disabled={!sucursal} onClick={exportar}>Exportar a Excel</Button>
      </>}>Informe del evento</Titulo>
      <Alerta tono="error">{error}</Alerta>
      {cargando && !r ? <div className="grid place-items-center py-20"><Spinner /></div> : r && (
        <div className="space-y-6">
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Kpi label="Total vendido" valor={pesos(res.total_vendido)} nota={`${res.ventas_pagadas} ventas · ticket ${pesos(res.ticket_promedio)}`} />
            <Kpi label="Unidades vendidas" valor={res.unidades_vendidas} nota={`Stock final: ${res.stock_final_unidades} u.`} />
            <Kpi label="Descuentos autorizados" valor={pesos(res.descuentos_autorizados)} nota={`A precio vigente: ${pesos(res.total_a_precio_vigente)}`} />
            <Kpi label="Observaciones" valor={res.ventas_con_observacion} nota={`${res.observaciones_pendientes} pendientes de revisión`} />
          </div>
          <div className="grid gap-4 lg:grid-cols-3">
            {[['Por medio de pago', res.total_por_medio], ['Por cajero', res.total_por_cajero], ['Por caja', res.total_por_terminal]].map(([t, o]) => (
              <Tarjeta key={t} titulo={t}>
                {Object.keys(o).length === 0 ? <p className="text-sm text-slate-500">Sin ventas.</p> : (
                  <ul className="space-y-1.5 text-sm">{Object.entries(o).map(([k, v]) => <li key={k} className="flex justify-between capitalize"><span>{k}</span><strong className="tabular-nums">{pesos(v)}</strong></li>)}</ul>
                )}
              </Tarjeta>
            ))}
          </div>
          <Tarjeta titulo="Boletas y Softland">
            <div className="flex flex-wrap gap-2">
              {Object.entries(res.boletas_por_estado).map(([k, v]) => <Badge key={k} tone={k === 'emitido' ? 'success' : 'warn'}>Boletas {k.replace('_', ' ')}: {v}</Badge>)}
              {Object.entries(res.envios_erp_por_estado).map(([k, v]) => <Badge key={k} tone={k === 'enviado' ? 'success' : 'warn'}>Softland {k}: {v}</Badge>)}
              {!Object.keys(res.boletas_por_estado).length && <span className="text-sm text-slate-500">Sin boletas.</span>}
            </div>
          </Tarjeta>
          <Tarjeta titulo={`Productos (${r.productos.length})`}>
            <Tabla
              columnas={[{ t: 'SKU' }, { t: 'Producto' }, { t: 'Precio', derecha: true }, { t: 'Cargado', derecha: true }, { t: 'Decrem.', derecha: true },
                { t: 'Vendido', derecha: true }, { t: 'Stock final', derecha: true }, { t: 'Monto', derecha: true }, { t: 'Desc.', derecha: true }]}
              filas={r.productos.map((p) => ({ key: p.id_producto, celdas: [p.sku, p.nombre, pesos(p.precio_evento ?? p.precio_normal), p.cargado, p.decrementos, p.vendido,
                <span key="s" className={p.stock_final < 0 ? 'font-bold text-red-600' : ''}>{p.stock_final}</span>, pesos(p.monto_vendido), p.descuento ? pesos(p.descuento) : '—'] }))}
              vacio="La sucursal no tiene productos en su surtido."
            />
          </Tarjeta>
          {r.observaciones.length > 0 && (
            <Tarjeta titulo="Ventas con observación">
              <Tabla columnas={[{ t: 'Venta' }, { t: 'Fecha' }, { t: 'Observación' }, { t: 'Revisión' }]}
                     filas={r.observaciones.map((o) => ({ key: o.id_venta, celdas: [o.numero, fechaHora(o.fecha_hora), o.observacion,
                       o.revisada ? <Badge key="b" tone="success">Revisada: {o.nota_revision}</Badge> : <Badge key="b" tone="warn">Pendiente</Badge>] }))} />
            </Tarjeta>
          )}
        </div>
      )}
    </>
  )
}
