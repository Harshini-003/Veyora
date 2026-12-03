param([ValidateSet('api', 'web')][string]$Service = 'web')
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
if ($Service -eq 'api') {
    & .\.venv\Scripts\python.exe -m uvicorn main:app --app-dir apps/api --host 127.0.0.1 --port 8000
} else {
    npm.cmd run dev --prefix apps/web -- --hostname 127.0.0.1
}
exit $LASTEXITCODE
