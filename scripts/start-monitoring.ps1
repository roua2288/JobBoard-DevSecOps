$ErrorActionPreference = "Stop"

Set-Location (Join-Path $PSScriptRoot "..")

function Check-Result {
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed"
    }
}

function New-RandomSecret {
    $value = python -c "import secrets; print(secrets.token_urlsafe(32))"
    Check-Result
    return $value
}

function Read-Password($message) {
    $secure = Read-Host $message -AsSecureString
    $credential = New-Object System.Net.NetworkCredential("", $secure)
    return $credential.Password
}

Write-Host "`n=== DOCKER CHECK ===" -ForegroundColor Cyan

docker info --format '{{.ServerVersion}}'
Check-Result

Write-Host "`n=== SECRETS ===" -ForegroundColor Cyan

$existing = docker container ls -a --format '{{.Names}}'

if ($existing -contains "jobboard-monitoring-jobboard-1") {
    $config = docker inspect jobboard-monitoring-jobboard-1 |
        ConvertFrom-Json

    foreach ($name in @("SECRET_KEY","METRICS_TOKEN","ADMIN_PASSWORD")) {
        $entry = $config[0].Config.Env |
            Where-Object { $_.StartsWith("$name=") } |
            Select-Object -First 1

        if ($entry) {
            [Environment]::SetEnvironmentVariable(
                $name,
                $entry.Substring($name.Length + 1),
                "Process"
            )
        }
    }

    Remove-Variable config, entry -ErrorAction SilentlyContinue
}

if (-not $env:SECRET_KEY) {
    $env:SECRET_KEY = New-RandomSecret
}

if (-not $env:METRICS_TOKEN) {
    $env:METRICS_TOKEN = New-RandomSecret
}

if (-not $env:ADMIN_PASSWORD) {
    $env:ADMIN_PASSWORD = Read-Password "JobBoard admin password"
}

if (-not $env:GRAFANA_ADMIN_PASSWORD) {
    if ($existing -contains "jobboard-monitoring-grafana-1") {
        $value = docker exec jobboard-monitoring-grafana-1 `
            cat /run/secrets/grafana_password 2>$null

        if ($LASTEXITCODE -eq 0 -and $value) {
            $env:GRAFANA_ADMIN_PASSWORD = [string]$value
        }
    }
}

if (-not $env:GRAFANA_ADMIN_PASSWORD) {
    $env:GRAFANA_ADMIN_PASSWORD = Read-Password "Grafana admin password"
}

if (-not $env:GRAFANA_ADMIN_PASSWORD -or -not $env:ADMIN_PASSWORD) {
    throw "Administrator passwords are required"
}

Write-Host "SECRETS_READY"

Write-Host "`n=== RUNTIME DIRECTORY ===" -ForegroundColor Cyan

New-Item -ItemType Directory -Force monitoring/runtime |
    Out-Null

if (-not (Test-Path monitoring/runtime/jobboard.jsonl)) {
    New-Item -ItemType File monitoring/runtime/jobboard.jsonl |
        Out-Null
}

Write-Host "`n=== ALLOY VOLUME INITIALIZATION ===" -ForegroundColor Cyan

docker volume create jobboard-monitoring_alloy-data |
    Out-Null
Check-Result

docker run --rm `
    --network none `
    --user 0:0 `
    --entrypoint sh `
    -v jobboard-monitoring_alloy-data:/data `
    grafana/alloy:v1.22.0 `
    -c "chown 10001:10001 /data && chmod 750 /data"
Check-Result

docker run --rm `
    --network none `
    --user 10001:10001 `
    --cap-drop ALL `
    --entrypoint sh `
    -v jobboard-monitoring_alloy-data:/data `
    grafana/alloy:v1.22.0 `
    -c "touch /data/.write-test && rm /data/.write-test && echo WRITE_OK"
Check-Result

$composeArgs = @(
    "-p", "jobboard-monitoring",
    "-f", "compose.yaml",
    "-f", "compose.monitoring.yaml",
    "-f", "compose.logging.yaml",
    "-f", "compose.alloy.yaml",
    "-f", "compose.grafana.yaml",
    "-f", "compose.dast.yaml"
)

Write-Host "`n=== COMPOSE VALIDATION ===" -ForegroundColor Cyan

docker compose @composeArgs config --quiet
Check-Result

Write-Host "`n=== START MONITORING STACK ===" -ForegroundColor Cyan

docker compose @composeArgs up -d --build
Check-Result

function Wait-Endpoint($name, $url) {
    for ($i = 0; $i -lt 30; $i++) {
        curl.exe --noproxy "*" -fsS --max-time 5 $url 2>$null |
            Out-Null

        if ($LASTEXITCODE -eq 0) {
            Write-Host "$name : READY" -ForegroundColor Green
            return
        }

        Start-Sleep -Seconds 5
    }

    throw "$name is not ready"
}

Write-Host "`n=== HEALTH CHECKS ===" -ForegroundColor Cyan

Wait-Endpoint "Prometheus" "http://127.0.0.1:9090/-/ready"
Wait-Endpoint "Loki" "http://127.0.0.1:3100/ready"
Wait-Endpoint "Alloy" "http://127.0.0.1:12345/-/ready"
Wait-Endpoint "Grafana" "http://127.0.0.1:3000/api/health"

$health = docker inspect --format '{{.State.Health.Status}}' `
    jobboard-monitoring-jobboard-1

if ($health -ne "healthy") {
    throw "JobBoard is not healthy"
}

Write-Host "JobBoard : HEALTHY" -ForegroundColor Green

docker compose @composeArgs ps

Write-Host "`nMONITORING STACK READY" -ForegroundColor Green
Write-Host "JobBoard   : http://localhost:8000"
Write-Host "Prometheus : http://localhost:9090"
Write-Host "Grafana    : http://localhost:3000/d/jobboard-security"
Write-Host "Loki       : http://localhost:3100"
Write-Host "Alloy      : http://localhost:12345"
