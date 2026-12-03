$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
python -m venv .venv
if ($LASTEXITCODE) { exit $LASTEXITCODE }
& .\.venv\Scripts\python.exe -m pip install -r apps/api/requirements.txt
if ($LASTEXITCODE) { exit $LASTEXITCODE }
npm.cmd ci --prefix apps/web
exit $LASTEXITCODE
