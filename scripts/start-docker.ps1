param(
    [ValidatePattern('^[a-z0-9][a-z0-9_-]*$')][string]$Project = 'veyora-smoke',
    [ValidateRange(30,300)][int]$TimeoutSeconds = 150,
    [switch]$NoBrowser,
    [switch]$OpenDemo
)

$ErrorActionPreference = 'Stop'
$docker = (Get-Command docker.exe -ErrorAction Stop).Source

function Get-Container([string]$Service) {
    $filters = @('--filter', "label=com.docker.compose.project=$Project",
                 '--filter', "label=com.docker.compose.service=$Service",
                 '--filter', 'label=com.docker.compose.oneoff=False')
    $containers = @(& $docker ps -aq @filters)
    if ($LASTEXITCODE -ne 0 -or $containers.Count -ne 1) {
        throw "Expected one existing $Service container in Compose project '$Project'. See README.md for first-time setup."
    }
    return $containers[0]
}

function Start-Existing([string]$Id, [string]$Service) {
    $running = & $docker inspect --format '{{.State.Running}}' $Id
    if ($LASTEXITCODE -ne 0) { throw "Could not inspect $Service." }
    if ($running -ne 'true') {
        & $docker start $Id | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "Could not start $Service." }
    }
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    do {
        $state = & $docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' $Id
        if ($LASTEXITCODE -ne 0) { throw "Could not check $Service readiness." }
        if ($state -in @('healthy', 'running')) { return }
        if ($state -in @('exited', 'dead')) { break }
        Start-Sleep -Seconds 2
    } while ([DateTime]::UtcNow -lt $deadline)
    throw "$Service failed its readiness check ($state). Inspect: docker logs --tail 100 $Id"
}

function Get-LoopbackUrl([string]$Id, [int]$ContainerPort) {
    $bindings = @(& $docker port $Id "$ContainerPort/tcp")
    if ($LASTEXITCODE -ne 0 -or $bindings.Count -ne 1 -or $bindings[0] -notmatch '^127\.0\.0\.1:(\d+)$') {
        throw "Expected one IPv4 loopback binding for container port $ContainerPort."
    }
    return "http://127.0.0.1:$($Matches[1])"
}

& $docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    $install = Split-Path (Split-Path (Split-Path $docker))
    $desktop = Join-Path $install 'Docker Desktop.exe'
    if (!(Test-Path -LiteralPath $desktop)) { throw 'Start Docker Desktop and run this script again.' }
    if (!(Get-Process -Name 'Docker Desktop' -ErrorAction SilentlyContinue)) {
        Start-Process -FilePath $desktop -WindowStyle Hidden
    }
    $deadline = [DateTime]::UtcNow.AddSeconds($TimeoutSeconds)
    do {
        Start-Sleep -Seconds 3
        & $docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { break }
    } while ([DateTime]::UtcNow -lt $deadline)
    if ($LASTEXITCODE -ne 0) { throw 'The Docker daemon is still unavailable.' }
}

# Existing Compose containers retain their creation-time environment and volume mappings.
$services = @{}
foreach ($service in @('mysql', 'redis', 'api', 'worker', 'web')) {
    $services[$service] = Get-Container $service
}
foreach ($service in @('mysql', 'redis', 'api', 'worker', 'web')) {
    Start-Existing $services[$service] $service
}

$web = Get-LoopbackUrl $services.web 3000
$api = Get-LoopbackUrl $services.api 8000
$ready = Invoke-RestMethod -Uri "$api/health/ready" -TimeoutSec 15
if ($ready.status -ne 'ready') { throw 'FastAPI did not report ready.' }
$sample = Invoke-RestMethod -Uri "$web/api/v1/demo" -TimeoutSec 15
if (!$sample.dataset.version) { throw 'The frontend did not return the FastAPI sample data.' }

Write-Output "Landing page: $web/"
Write-Output "Sample workspace: $web/workspace?demo=1"
Write-Output "Private workspace: $web/workspace"
Write-Output "Swagger API: $api/docs"
if (!$NoBrowser) {
    Start-Process -FilePath "$web/" -WindowStyle Normal
    if ($OpenDemo) { Start-Process -FilePath "$web/workspace?demo=1" -WindowStyle Normal }
}
