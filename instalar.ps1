# Instalación de POS Modular en el PC servidor (Windows, PowerShell).
# Uso: .\instalar.ps1            instalación limpia, pide el primer administrador
#      .\instalar.ps1 --demo     con datos de demostración
# Si Windows bloquea el script: Set-ExecutionPolicy -Scope Process Bypass
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Aviso($t) { Write-Host "`n$t" -ForegroundColor Cyan }
function Falla($t) { Write-Host "`nError: $t" -ForegroundColor Red; exit 1 }

$py = if ($env:PYTHON) { $env:PYTHON } elseif (Get-Command py -ErrorAction SilentlyContinue) { "py" } else { "python" }
& $py -c "import sys; sys.exit(sys.version_info < (3, 10))"
if ($LASTEXITCODE -ne 0) { Falla "Se necesita Python 3.10 o superior (https://www.python.org/downloads/)." }

Aviso "1/3 · Interfaz"
$npm = Get-Command npm -ErrorAction SilentlyContinue
if ((Test-Path dist\index.html) -and -not $npm) {
  Write-Host "Se usa la interfaz ya compilada (dist\)."
} else {
  if (-not $npm) { Falla "Se necesita Node.js 18 o superior para compilar la interfaz (https://nodejs.org)." }
  npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { Falla "npm ci falló." }
  npm run build; if ($LASTEXITCODE -ne 0) { Falla "npm run build falló." }
}

Aviso "2/3 · Servidor (Python)"
Set-Location backend
if (-not (Test-Path .venv)) { & $py -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -q --upgrade pip
.\.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Falla "No se pudieron instalar las dependencias." }

Aviso "3/3 · Base de datos y administrador"
.\.venv\Scripts\python.exe -m app init @args
if ($LASTEXITCODE -ne 0) { Falla "La inicialización falló." }

Aviso "Listo."
Write-Host "Revise backend\.env (datos del emisor e integraciones; sin URLs quedan en modo simulado)."
Write-Host "Para iniciar el servidor:  cd backend; .\.venv\Scripts\python.exe -m app"
