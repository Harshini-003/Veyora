$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot)
$stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss')
$out = Join-Path '.local/backups' $stamp
New-Item -ItemType Directory -Path $out -Force | Out-Null
docker compose exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_PASSWORD" mysqldump --single-transaction --no-tablespaces -u veyora veyora > /tmp/veyora-backup.sql'
if ($LASTEXITCODE) { exit $LASTEXITCODE }
docker compose cp mysql:/tmp/veyora-backup.sql (Join-Path $out 'veyora.sql')
if ($LASTEXITCODE) { exit $LASTEXITCODE }
docker compose exec -T api tar -czf /tmp/veyora-artifacts.tgz -C /data .
if ($LASTEXITCODE) { exit $LASTEXITCODE }
docker compose cp api:/tmp/veyora-artifacts.tgz (Join-Path $out 'artifacts.tgz')
exit $LASTEXITCODE
