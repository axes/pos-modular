# AGENTS.md — POS Modular

Instrucciones comunes para cualquier agente de código (Claude Code, Cursor, Grok Bot, Codex u otros).
Son genéricas a propósito: cada agente debe leer el código y la documentación que necesite antes de actuar.

## Proyecto
Sistema de punto de venta para eventos y tiendas (proyecto PEP801, AIEP; caso de referencia Devir Chile).
- `src/` — interfaz React 19 + Vite + Tailwind 4. `src/pos/caja` y `src/pos/admin` son el MVP conectado al backend;
  el resto (`screens/`, `DemoApp.jsx`, `data/`) es el modo demostración con datos ficticios.
- `backend/` — API FastAPI + SQLAlchemy 2 + Pydantic v2, SQLite en desarrollo. Ver `backend/README.md`.
- `docs/` — despliegue y **registro de decisiones** (`docs/DECISIONES.md`).
- Integraciones externas (Transbank, Blueline, Softland/ERP) están **simuladas**: no conectar servicios reales sin acuerdo explícito.

## Comandos
```bash
# Backend (desde backend/)
python3 -m venv .venv && source .venv/bin/activate   # o: uv venv && uv pip install -r requirements-dev.txt
pip install -r requirements-dev.txt
ruff check .          # lint (debe quedar limpio)
pytest                # pruebas (deben pasar todas)
python -m app init --demo   # primera vez: base de datos con datos de demostración
python -m app         # servidor en :8000 (caja en /, admin en /admin, API en /docs)
alembic revision --autogenerate -m "..."   # si cambias app/models.py (revisa y sube la migración)

# Frontend (desde la raíz)
npm ci
npm run build         # el backend sirve dist/ si existe
npm run dev           # desarrollo en :5173, /api se redirige al backend
```
Credenciales de demostración: ver `README.md`.

## Reglas de trabajo
- **Una rama por agente y por tarea**, con prefijo del agente (`claude/…`, `cursor/…`, `grok/…`, `codex/…`). Nunca trabajar
  directamente en `main`. Los cambios entran por pull request y los revisa una persona antes del merge.
- No trabajar dos agentes a la vez sobre los mismos archivos. Antes de empezar, sincroniza con `main`.
- Antes de proponer un cambio: `ruff check .` y `pytest` en verde si tocaste el backend; `npm run build` sin errores si tocaste
  el frontend. Indica en el PR qué se probó y qué no.
- Compatibilidad: el backend debe funcionar con **Python 3.10** (CI) y 3.12 (Docker/Railway).
- Montos en **CLP enteros** calculados siempre en el servidor; fechas en UTC con zona horaria (ver `docs/DECISIONES.md`).
- Si una decisión cambia el diseño, agrega una entrada en `docs/DECISIONES.md` siguiendo el formato existente.
- Interfaz, documentación y mensajes de commit **en español**.
- No subir secretos ni datos locales: `.env`, `*.db`, `.jwt_secret` y `media/` están en `.gitignore`.

## Despliegue (staging en Railway)
- Railway despliega la rama **`staging`**. Publicar (`git push origin main:staging`) **solo si la persona lo pide**, después
  de que el cambio esté en `main`. Pasos y verificación en `docs/DESPLIEGUE_RAILWAY.md`.
- En staging no repetir inicios de sesión fallidos: 5 fallos bloquean al usuario 5 minutos.
