# Porta de entrada da skill. Uso: powershell -NoProfile -ExecutionPolicy Bypass -File ev.ps1 <comando> [opções]
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$casa = if ($env:EDITAR_VIDEO_CASA) { $env:EDITAR_VIDEO_CASA } else { Join-Path $env:USERPROFILE '.editar-video' }
$cmd = if ($args.Count) { "$($args[0])".ToLower() } else { 'ajuda' }
$resto = @(); if ($args.Count -gt 1) { $resto = @($args[1..($args.Count - 1)]) }

if ($cmd -eq 'diagnostico') { & (Join-Path $aqui 'diagnostico.ps1') @resto; exit $LASTEXITCODE }
if ($cmd -eq 'instalar') { & (Join-Path $aqui 'instalar.ps1') @resto; exit $LASTEXITCODE }

$ficha = Join-Path $casa 'instalado.json'
if (-not (Test-Path -LiteralPath $ficha)) {
    Write-Output 'PROBLEMA: as ferramentas da edição ainda não foram instaladas neste computador.'
    Write-Output 'O QUE FAZER: rode primeiro o comando "diagnostico" e depois "instalar".'
    exit 3
}
$py = (Get-Content -LiteralPath $ficha -Raw -Encoding UTF8 | ConvertFrom-Json).python
if (-not (Test-Path -LiteralPath $py)) {
    Write-Output 'PROBLEMA: a pasta das ferramentas foi movida ou apagada.'
    Write-Output 'O QUE FAZER: rode "instalar" de novo. Ele baixa só o que estiver faltando.'
    exit 3
}
$env:PYTHONUTF8 = '1'; $env:PYTHONIOENCODING = 'utf-8'; $env:PYTHONDONTWRITEBYTECODE = '1'; $env:PYTHONNOUSERSITE = '1'
Remove-Item Env:PYTHONPATH, Env:PYTHONHOME -ErrorAction SilentlyContinue
# O Windows PowerShell não escapa aspas nem barra final sozinho ao chamar programas
$lista = @((Join-Path $aqui 'ev.py'), $cmd) + $resto | ForEach-Object { ("$_" -replace '(\\*)"', '$1$1\"') -replace '(\\+)$', '$1$1' }
$ErrorActionPreference = 'Continue'
& $py @lista
exit $LASTEXITCODE
