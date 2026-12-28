# Portafolio final — POS Modular (PEP801, AIEP)

Paquete de evidencias técnicas del MVP **POS Modular**, preparado el 22-12-2026 a partir del repositorio
[github.com/axes/pos-modular](https://github.com/axes/pos-modular), rama `main`, commit `2bec9f8`.

| | |
|---|---|
| MVP (staging) | https://pos-modular-production-5090d4e0.up.railway.app · administración en `/admin` |
| Prototipo visual original | https://pos-modular-ten.vercel.app |
| Repositorio | https://github.com/axes/pos-modular |

Este paquete es de **auditoría y evidencias**: no modifica el código, no usa credenciales reales y no realiza
operaciones en el staging compartido. Las integraciones tributarias y con el ERP aparecen **simuladas**, como funcionan
hoy en el MVP.

## Informe breve

**1. Estado técnico.** MVP funcional de caja y administración sobre FastAPI, SQLite y React, con migraciones,
instalador y despliegue en Railway. Las integraciones con Blueline, Softland y email están implementadas como
adaptadores y probadas contra servidores simulados; Transbank no está integrado (requiere su SDK); el tótem existe solo
en el prototipo. Es un MVP académico, no una solución comercial terminada. → `informes/ESTADO_MVP.md`

**2. Funcionalidades verificadas.** Ingreso de cajeros y selección de caja, venta asistida (también en móvil), cobro con
tarjeta (registro del voucher) y efectivo, boleta simulada en PDF con estado y reintento por paso, sucursales con copia de
evento, productos, usuarios, stock con historial auditable, carga desde Excel, anulación con nota de crédito e informe
exportable a Excel. → EV-01 a EV-08

**3. Pruebas.** 92 pruebas automatizadas con pytest, 92 aprobadas, 0 fallidas, 0 omitidas, en Python 3.10 y 3.13;
ruff sin observaciones; compilación de la interfaz sin errores; CI de GitHub Actions exitosa en el commit evaluado. Sin
pruebas automatizadas de la interfaz ni validación con servicios reales. → `informes/PRUEBAS_Y_QA.md`, PR-01

**4. Correcciones y mejoras.** Sesión del cajero que se cerraba ante un PIN de autorización incorrecto (PR #2), vista
móvil sin productos visibles (commit `135f630`), incompatibilidad con Python 3.10 (commit `cec706e`) y PRs encadenados
que no llegaron a `main` (PR #12). La auditoría dejó además tres observaciones (O-1 a O-3) en `ESTADO_MVP.md`.

**5. Competencias de Ingeniería en Informática.** Análisis de requisitos a partir de una operación real; diseño de
arquitectura modular y modelo de datos (16 tablas, 3 migraciones); desarrollo backend y frontend; seguridad
(autenticación por perfil, hash de credenciales, bloqueo por intentos); integración de sistemas mediante adaptadores;
pruebas automatizadas e integración continua; despliegue con contenedores; documentación técnica y registro de
decisiones (34). → EV-09, EV-10, `informes/EVOLUCION_PROYECTO.md`

**6. Agentes IA.** Claude se usó como agente de desarrollo supervisado (18 de 21 commits con coautoría registrada; los
12 PRs salen de ramas `claude/…`), bajo las reglas de `AGENTS.md`. El equipo definió requisitos y alcance, tomó las
decisiones, revisó e integró cada PR y probó la aplicación. El uso de ChatGPT debe completarlo el equipo (no queda
registrado en el repositorio). → `informes/EVOLUCION_PROYECTO.md`

**7. Riesgos y pendientes.** Validar Blueline, Softland y email con endpoints reales; clave de idempotencia en Softland;
respaldo automático; Transbank (bloqueado por el SDK); nota de crédito automática; HTTPS en red local; tótem; piloto en un
evento real. → `informes/ESTADO_MVP.md`, sección 4

**8. Ubicación de cada evidencia.** → `informes/INDICE_EVIDENCIAS.md`

## Contenido

```text
portafolio-final/
├── README.md                      este resumen
├── evidencias/
│   ├── funcionales/               EV-01 a EV-08 (capturas reales de la aplicación)
│   ├── tecnicas/                  EV-09 arquitectura · EV-10 repositorio
│   └── pruebas/                   PR-01, PR-02 y reportes JUnit de pytest
├── diagramas/                     arquitectura del MVP (SVG y PNG) y modalidades de despliegue
├── informes/
│   ├── ESTADO_MVP.md
│   ├── PRUEBAS_Y_QA.md
│   ├── EVOLUCION_PROYECTO.md
│   └── INDICE_EVIDENCIAS.md
└── video/
    └── GUION_DEMOSTRACION.md
```

## Pendiente de completar por el equipo

- Uso de ChatGPT en `informes/EVOLUCION_PROYECTO.md` (sección 2).
- Si se desea, una breve descripción cualitativa de la validación exploratoria de Tamara Villarroel (sin cifras que no
  se hayan registrado).
