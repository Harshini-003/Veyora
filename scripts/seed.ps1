$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
& .\.venv\Scripts\python.exe -c "import sys; sys.path.insert(0,'apps/api'); from analytics import demo; from pathlib import Path; p=Path('.local/seed'); p.mkdir(parents=True, exist_ok=True); demo().to_csv(p/'celestial-retail-synthetic-v1.csv', index=False)"
exit $LASTEXITCODE
