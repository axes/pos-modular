# Despliegue de POS Modular en red local

Frontend y backend viven en el mismo repositorio, pero se usan de dos formas distintas:

| Uso | Qué se publica | Dónde |
|---|---|---|
| **Demostración** | Solo el frontend, con datos ficticios | Vercel (https://pos-modular-ten.vercel.app) |
| **Operación (MVP)** | Backend + frontend servidos por el mismo programa | Un PC servidor en la red local del evento o tienda |

## Cómo funciona en la red local

Un solo PC ejecuta el **servidor POS** (FastAPI + base de datos). Ese mismo servidor publica la interfaz.
Los demás terminales **no instalan nada**: abren el navegador en `http://IP-DEL-SERVIDOR:8000`.
Todos leen y escriben en la misma base de datos, por lo que quedan sincronizados.

```
            Red local (Wi-Fi o cable)
 ┌──────────────────────────┐
 │ PC 1 · Servidor + Caja 1 │ ← http://localhost:8000
 │ FastAPI + SQLite + UI    │
 └────────────┬─────────────┘
      ┌───────┴────────┬─────────────────┐
 ┌────┴─────┐    ┌─────┴────┐      ┌─────┴────┐
 │ Caja 2   │    │ Caja 3   │      │ Tótem 1  │  ← http://192.168.1.10:8000
 │ navegador│    │ navegador│      │ navegador│
 └──────────┘    └──────────┘      └──────────┘
```

### Topología A — el servidor también es la Caja 1 (mínima)
1. En el PC 1, instalar y arrancar el servidor (ver abajo). Ese PC usa `http://localhost:8000` y actúa como Caja 1.
2. En la Caja 2, Caja 3, etc., abrir `http://IP-DEL-PC1:8000` en el navegador.

### Topología B — servidor dedicado (con más infraestructura)
Igual que la A, pero el PC servidor no se usa para vender: todas las cajas y tótems se conectan por IP.
No cambia nada en el código; solo cuál PC se usa como terminal.

Cada terminal se identifica con su nombre al **abrir caja** (`"Caja 1"`, `"Caja 2"`, `"Tótem 1"`).
El sistema no permite dos cajas abiertas con el mismo nombre de terminal.

## Instalar y arrancar el servidor

Requisitos: Python 3.10 o superior y Node.js 18 o superior (solo para compilar la interfaz).

```bash
git clone https://github.com/axes/pos-modular.git
cd pos-modular
npm install && npm run build        # genera dist/ (la interfaz)
cd backend
python3 -m venv .venv
source .venv/bin/activate           # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m app                       # escucha en 0.0.0.0:8000
```

Al iniciar, la consola muestra las dos direcciones:

```
POS Modular — este PC:          http://localhost:8000
POS Modular — otros terminales: http://192.168.1.10:8000
```

Para actualizar: `git pull`, `npm run build` y reiniciar `python -m app`.

## Requisitos de red

- **IP fija del servidor:** reservar la IP en el router (reserva DHCP) para que los terminales no pierdan la dirección.
- **Firewall:** permitir conexiones entrantes al puerto 8000 en el PC servidor (en Windows: regla de entrada TCP 8000).
- **WSL2 (Windows):** por defecto, un servidor dentro de WSL solo es accesible desde el mismo PC. Para que otros
  terminales lo alcancen, activar la red en modo *mirrored* en `%UserProfile%\.wslconfig`:

  ```ini
  [wsl2]
  networkingMode=mirrored
  ```

  y reiniciar con `wsl --shutdown`. Alternativa: ejecutar el servidor con Python instalado directamente en Windows.
- Pagos (Transbank) y emisión tributaria (Blueline) requerirán internet cuando se integren; la venta local funciona
  solo con la red interna.

## Configuración (variables `POS_`, archivo `backend/.env`)

| Variable | Por defecto | Uso |
|---|---|---|
| `POS_HOST` | `0.0.0.0` | Interfaz de red; `127.0.0.1` restringe al propio PC |
| `POS_PORT` | `8000` | Puerto |
| `POS_DATABASE_URL` | `sqlite:///./pos.db` | Base de datos; PostgreSQL si se necesita más carga |
| `POS_FRONTEND_DIST` | `../dist` | Carpeta de la interfaz compilada |

## Respaldo

La base de datos es el archivo `backend/pos.db` (y sus archivos `-wal`/`-shm` mientras corre).
Para respaldar, detener el servidor y copiar `pos.db`.

## Desarrollo (frontend y backend por separado)

```bash
# terminal 1
cd backend && source .venv/bin/activate && uvicorn app.main:app --reload
# terminal 2 (raíz)
npm run dev        # http://localhost:5173
```
