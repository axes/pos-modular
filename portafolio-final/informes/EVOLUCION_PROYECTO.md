# Evolución del proyecto y uso de agentes IA — POS Modular

Fechas y commits tomados del historial de `main` en github.com/axes/pos-modular. La cantidad de pruebas corresponde a
las funciones `test_` presentes en `backend/tests` en cada commit.

## 1. Línea de tiempo

| # | Etapa | Fecha | Respaldo | Resultado |
|---|---|---|---|---|
| 1 | **Diseño conceptual** | hasta 24-11-2026 | Informes académicos de las semanas 4 a 6 y documento de prototipo conceptual del Entregable II | Problema, requisitos, mockups, componentes y diagramas del POS |
| 2 | **Prototipo frontend navegable** | 01-12-2026 | Commit `ac22d41`; despliegue en Vercel | React + Vite + Tailwind, datos ficticios, 7 vistas de evidencia (POS, cobro, tótem, panel) |
| 3 | **Backend y base de datos** | 08-12-2026 | Commits `572dd56` → `0ae3c6c` → `3055276` | FastAPI + SQLAlchemy + SQLite; catálogo, ventas, sucursales, turnos y stock auditado. Pruebas: 12 → 40 → 68 |
| 4 | **Funcionalidades de caja y administración** | 08 y 09-12-2026 | Commits `70be2e7`, `7ddd87a`, `0cf8b2a` | Operación de eventos (carga Excel, copia de evento, informe), interfaz de caja y `/admin` conectadas al backend. Pruebas: 70 |
| 5 | **Pruebas automatizadas y CI** | desde 08-12-2026 | `backend/tests`, workflow «backend» de GitHub Actions | Cada incremento agregó pruebas; la CI ejecuta ruff y pytest en Python 3.10 en cada cambio del backend |
| 6 | **Despliegue del MVP en Railway** | 09-12-2026 | Commit `2b8a7ad`; PR #3 (15-12) | Imagen Docker con interfaz y API, volumen persistente, HTTPS, integraciones simuladas |
| 7 | **Validación y correcciones** | 12 al 22-12-2026 | PRs #1 a #12 | Corrección de sesión (PR #2), vista móvil y lector con cámara (#4, #5, #6), instalación limpia y migraciones (#7), boleta PDF, email y reintentos (#8), anulación con nota de crédito (#9), Excel (#10), documentación (#11), integración en `main` (#12). Pruebas: 71 → 77 → 92 |
| 8 | **Integraciones externas pendientes** | — | `docs/MEJORAS_FUTURAS.md` | Validación con endpoints reales de Blueline y Softland, Transbank (requiere SDK), nota de crédito automática |

El registro de decisiones (`docs/DECISIONES.md`, D-001 a D-034) documenta por qué cambió cada parte del diseño. Por
ejemplo, D-002 (el prototipo evoluciona a MVP), D-011 y D-012 (sucursal, caja y turno según la operación real de
eventos), D-022 (pago con Transbank externo), D-031 (instalación y migraciones).

## 2. Uso de agentes de inteligencia artificial

### Claude (Anthropic)

Verificable en el repositorio: 18 de los 21 commits de `main` llevan la marca `Co-Authored-By: Claude` (modelos
Claude Opus 5.5 y, en un caso, Claude Sonnet 5.5), y los 12 PRs se crearon desde ramas `claude/…`. Se usó como agente de desarrollo
supervisado para:

- Proponer y escribir código del backend y la interfaz a partir de los requisitos que entregaba el equipo.
- Escribir las pruebas automatizadas y ejecutarlas antes de cada propuesta.
- Redactar documentación técnica (README, guías de despliegue, registro de decisiones) y las descripciones de los PRs,
  indicando qué se probó y qué no.
- Generar capturas de evidencia con un navegador automatizado y revisar el estado del repositorio.

El archivo `AGENTS.md` fija las reglas para cualquier agente: una rama por tarea, cambios solo por pull request, pruebas
en verde antes de proponer, nada de secretos en el repositorio y no conectar servicios reales sin acuerdo explícito.

### ChatGPT (OpenAI)

> **[Completar por el equipo]:** describir en qué etapas y para qué se usó ChatGPT (por ejemplo, redacción o revisión
> de informes, ideación). Este uso no queda registrado en el repositorio, por lo que no se puede verificar desde aquí.

### Qué hicieron los integrantes del equipo

Los agentes no tomaron decisiones de producto ni integraron cambios por sí solos. El equipo:

- Definió el problema, el alcance y los requisitos a partir de la operación real de ventas en eventos del caso de
  referencia (sucursales por evento, carga de stock desde Excel, flujo del cajero, boleta y ERP).
- Tomó las decisiones de diseño y de alcance (por ejemplo: un cajero por caja, venta sin stock con observación, nota de
  crédito obligatoria con PIN, dejar Transbank pendiente por falta del SDK, Railway para el staging).
- Revisó e integró los 12 pull requests en GitHub.
- Configuró los ambientes (Vercel y Railway) y mantuvo las credenciales fuera del repositorio.
- Probó la aplicación de forma manual: validación exploratoria preliminar (Tamara Villarroel) y revisión en teléfono del
  staging, que permitió detectar el problema de la vista móvil (commit `135f630`).

### Adaptación ágil

Incorporar un backend, un staging en la nube y agentes de IA no estaba en el plan inicial del prototipo. Fue una
adaptación incremental del proyecto, propia del trabajo ágil: se mantuvieron los objetivos (un POS modular para ventas en
comercios y eventos, con trazabilidad y gestión de stock) y se cambió el cómo, registrando cada cambio en
`docs/DECISIONES.md`.

## 3. Herramientas de innovación aplicadas

| Herramienta | Cómo se aplicó | Evidencia |
|---|---|---|
| **Metodología ágil y desarrollo incremental** | Entregas semanales; el backend se construyó en 4 incrementos, cada uno funcional y con pruebas; luego PRs pequeños por funcionalidad | Historial de commits (EV-10a), PRs (EV-10b) |
| **Lean Startup (Construir-Medir-Aprender)** | Construir: prototipo y luego MVP. Medir: uso en staging y revisión en dispositivos reales. Aprender: ajustes como la vista móvil, el reintento por paso y la anulación con nota de crédito | Commits `135f630`, PRs #4–#9 |
| **Control de versiones con Git** | Repositorio público, una rama por tarea, pull requests con descripción de lo probado, historial trazable | EV-10a, EV-10b |
| **Pruebas automatizadas** | 92 pruebas con pytest, lint con ruff, CI en GitHub Actions; la cantidad de pruebas creció con cada incremento (12 → 92) | `PRUEBAS_Y_QA.md`, PR-01 |
| **Arquitectura modular** | Servicios separados por dominio; integraciones como adaptadores que funcionan simulados sin configuración; mismo código para red local y nube | Diagrama EV-09 |
| **Agentes de IA supervisados** | Agente de desarrollo con reglas escritas (`AGENTS.md`), revisión humana de cada PR y registro de coautoría en los commits | Sección 2 |
