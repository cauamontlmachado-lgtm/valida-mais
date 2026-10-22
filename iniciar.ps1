$ErrorActionPreference = 'Stop'
$taskPython = Join-Path $PSScriptRoot 'venv\Scripts\python.exe'
$taskRun = Join-Path $PSScriptRoot 'run.py'
if (-not (Test-Path -LiteralPath $taskPython)) {
    throw 'Ambiente Python não encontrado. Consulte o README.md para instalar.'
}
& $taskPython $taskRun
