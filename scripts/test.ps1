$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
Push-Location apps/api
try { & ..\..\.venv\Scripts\python.exe -m pytest -q; $testStatus = $LASTEXITCODE }
finally { Pop-Location }
if ($testStatus) { exit $testStatus }
npm.cmd run build --prefix apps/web
exit $LASTEXITCODE
