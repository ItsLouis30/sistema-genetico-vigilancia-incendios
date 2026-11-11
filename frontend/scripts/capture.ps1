param(
  [Parameter(Mandatory=$true)][string]$Output,
  [int]$Width = 1440,
  [int]$Height = 900,
  [string]$Route = '/',
  [switch]$Smoke,
  [switch]$ExperimentQa
)

$ErrorActionPreference = 'Stop'
$project = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$frontend = Join-Path $project 'frontend'
$backendProcess = $null
$frontendProcess = $null
try {
  $backendProcess = Start-Process -FilePath (Get-Command python).Source -ArgumentList @('-m','uvicorn','backend.api:app','--host','127.0.0.1','--port','8000') -WorkingDirectory $project -WindowStyle Hidden -PassThru
  $frontendProcess = Start-Process -FilePath (Get-Command node).Source -ArgumentList @('node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','5173') -WorkingDirectory $frontend -WindowStyle Hidden -PassThru
  $ready = $false
  for ($i=0; $i -lt 40; $i++) {
    try {
      $backend = Invoke-WebRequest 'http://127.0.0.1:8000/health' -UseBasicParsing -TimeoutSec 1
      $page = Invoke-WebRequest 'http://127.0.0.1:5173/' -UseBasicParsing -TimeoutSec 1
      if ($backend.StatusCode -eq 200 -and $page.StatusCode -eq 200) { $ready = $true; break }
    } catch { Start-Sleep -Milliseconds 500 }
  }
  if (-not $ready) { throw 'Los servidores locales no respondieron.' }
  $outputPath = [IO.Path]::GetFullPath($Output)
  New-Item -ItemType Directory -Force -Path (Split-Path $outputPath) | Out-Null
  if ($ExperimentQa) {
    & (Get-Command python).Source (Join-Path $frontend 'scripts/experiment_qa.py') $outputPath
    if ($LASTEXITCODE -ne 0) { throw 'La prueba de cuatro corridas falló.' }
  } elseif ($Smoke) {
    & (Get-Command python).Source (Join-Path $frontend 'scripts/smoke_ui.py')
    if ($LASTEXITCODE -ne 0) { throw 'La prueba de interfaz falló.' }
  } else {
    & (Get-Command python).Source (Join-Path $frontend 'scripts/visual_qa.py') $outputPath '--width' $Width '--height' $Height '--route' $Route
    if (-not (Test-Path -LiteralPath $outputPath)) { throw 'Chrome no generó la captura.' }
    Write-Output $outputPath
  }
} finally {
  if ($frontendProcess) { Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue }
  if ($backendProcess) { Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue }
}
