# Instala tudo em %USERPROFILE%\.editar-video. Pode ser interrompido e rodado de novo: continua de onde parou.
param([ValidateSet('leve', 'completo', 'auto')][string]$Modo = 'auto')
$ErrorActionPreference = 'Stop'; $ProgressPreference = 'SilentlyContinue'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path; $lista = Join-Path $aqui 'instalacao'
$casa = if ($env:EDITAR_VIDEO_CASA) { $env:EDITAR_VIDEO_CASA } else { Join-Path $env:USERPROFILE '.editar-video' }
$itens = Get-Content -LiteralPath (Join-Path $lista 'itens.json') -Raw -Encoding UTF8 | ConvertFrom-Json

function Exit-Problema([string]$oque, [string]$fazer) { Write-Output "PROBLEMA: $oque"; Write-Output "O QUE FAZER: $fazer"; exit 1 }
function Test-Etapa([string]$n) { Test-Path -LiteralPath (Join-Path $casa "etapas\$n.ok") }
function Set-Etapa([string]$n) { Set-Content -LiteralPath (Join-Path $casa "etapas\$n.ok") -Value (Get-Date -Format s) -Encoding ASCII }
function Get-Arquivo([string]$url, [string]$destino, [string]$sha, [double]$mb) {
    if (Test-Path -LiteralPath $destino) { return }
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destino) | Out-Null
    # queda de conexão não é erro fatal: continua do ponto em que parou, enquanto o arquivo estiver crescendo
    $ErrorActionPreference = 'Continue'; $parte = "$destino.parte"; $trocado = 0; $vez = 0; $antes = 0
    while ($vez -lt 5) {
        $vez++
        & curl.exe -sSfL --connect-timeout 30 --speed-limit 1000 --speed-time 60 --retry 2 -C - -o $parte $url 2>&1 | Out-Null; $fim = $LASTEXITCODE
        if ((Test-Path -LiteralPath $parte) -and (Get-FileHash -LiteralPath $parte -Algorithm SHA256).Hash -eq $sha) { Move-Item -LiteralPath $parte -Destination $destino -Force; return }
        # arquivo completo com conteúdo diferente: recomeça do zero; incompleto: continua
        if ((Test-Path -LiteralPath $parte) -and ($fim -eq 0 -or $fim -eq 33 -or (Get-Item -LiteralPath $parte).Length -ge ($mb * 1e6 - 60000))) { Remove-Item -LiteralPath $parte -Force; $trocado++ }
        if ($trocado -ge 2) { Exit-Problema "o arquivo $(Split-Path -Leaf $destino) de $(([uri]$url).Host) veio diferente do esperado, e por segurança não foi usado." 'baixe a versão mais nova desta skill. O site oficial pode ter trocado o arquivo, ou a rede está alterando os downloads.' }
        $agora = if (Test-Path -LiteralPath $parte) { (Get-Item -LiteralPath $parte).Length } else { 0 }
        if ($agora -gt $antes + 2e6) { $vez = 1; Write-Output "      a conexão caiu; continuando de $([math]::Round($agora / 1e6)) MB" }
        $antes = $agora; Start-Sleep -Seconds (3 * $vez)
    }
    Exit-Problema "não consegui baixar $(Split-Path -Leaf $destino) de $(([uri]$url).Host)." 'confira a internet e rode a instalação de novo. O que já foi baixado não se perde. Se a rede for de empresa, ela pode estar bloqueando esse site.'
}
function Invoke-Passo([string]$programa, [string[]]$opcoes, [string]$oque) {
    $registro = Join-Path $casa 'instalacao.log'; $antes = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
    & $programa @opcoes 2>&1 | ForEach-Object { "$_" } | Out-File -LiteralPath $registro -Append -Encoding utf8
    $codigo = $LASTEXITCODE; $ErrorActionPreference = $antes
    if ($codigo -ne 0) {
        Get-Content -LiteralPath $registro -Tail 12 -Encoding UTF8 | ForEach-Object { Write-Output "  | $_" }
        Exit-Problema "a etapa ""$oque"" não terminou." "rode a instalação de novo. Se parar no mesmo ponto, veja o arquivo $registro"
    }
}

$d = & (Join-Path $aqui 'diagnostico.ps1') -Json | Out-String | ConvertFrom-Json
if ($d.problemas) { Exit-Problema ($d.problemas -join ' ') 'resolva o ponto acima e rode de novo.' }
if ($Modo -eq 'auto') { $Modo = $d.modo }
if ($Modo -eq 'completo' -and -not $d.placa) { Exit-Problema 'o modo completo precisa de uma placa NVIDIA com 4 GB ou mais.' 'instale o modo leve.' }
New-Item -ItemType Directory -Force -Path (Join-Path $casa 'etapas'), (Join-Path $casa 'baixados'), (Join-Path $casa 'nltk_data') | Out-Null
Write-Output "Instalando o modo $Modo em $casa"

# 1. Programas
$n = 0
foreach ($p in $itens.programas) {
    $n++; if (Test-Etapa $p.nome) { continue }
    Write-Output "[1/5] $($p.nome) ($n de $($itens.programas.Count))"
    $zip = Join-Path $casa "baixados\$($p.nome).zip"; Get-Arquivo $p.url $zip $p.sha256 $p.mb
    $tmp = Join-Path $casa "baixados\$($p.nome)"; if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
    Expand-Archive -LiteralPath $zip -DestinationPath $tmp -Force
    $origem = $tmp; $dentro = @(Get-ChildItem -LiteralPath $tmp); if ($dentro.Count -eq 1 -and $dentro[0].PSIsContainer) { $origem = $dentro[0].FullName }
    $final = Join-Path $casa $p.nome; if (Test-Path -LiteralPath $final) { Remove-Item -LiteralPath $final -Recurse -Force }
    Move-Item -LiteralPath $origem -Destination $final
    if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Recurse -Force }
    Remove-Item -LiteralPath $zip -Force; Set-Etapa $p.nome
}
$uv = Join-Path $casa 'uv\uv.exe'; $node = Join-Path $casa 'node\node.exe'; $ffmpeg = Join-Path $casa 'ffmpeg\bin\ffmpeg.exe'
$python = Join-Path $casa 'venv\Scripts\python.exe'

# 2. Python e bibliotecas
$env:UV_PYTHON_INSTALL_DIR = Join-Path $casa 'python'; $env:UV_CACHE_DIR = Join-Path $casa 'baixados\uv'; $env:UV_NO_CONFIG = '1'; $env:UV_PYTHON_PREFERENCE = 'only-managed'
$env:UV_HTTP_TIMEOUT = '300'; $env:UV_PYTHON_INSTALL_REGISTRY = '0'; Remove-Item Env:VIRTUAL_ENV, Env:PYTHONPATH, Env:PYTHONHOME -ErrorAction SilentlyContinue
if (-not (Test-Etapa 'python')) {
    Write-Output '[2/5] Python'
    Invoke-Passo $uv @('python', 'install', '3.12', '--no-bin') 'instalar o Python'
    Invoke-Passo $uv @('venv', '--clear', '--python', '3.12', (Join-Path $casa 'venv')) 'preparar o Python'
    Set-Etapa 'python'
}
if (-not (Test-Etapa "bibliotecas-$Modo")) {
    Write-Output "[2/5] Bibliotecas do modo $Modo (é a parte mais demorada)"
    if ($Modo -eq 'completo') {
        Invoke-Passo $uv @('pip', 'install', '--python', $python, '--index-url', 'https://download.pytorch.org/whl/cu126', 'torch==2.8.0', 'torchvision==0.23.0', 'torchaudio==2.8.0') 'instalar o PyTorch'
    }
    Invoke-Passo $uv @('pip', 'install', '--python', $python, '-c', (Join-Path $lista 'versoes.txt'), '-r', (Join-Path $lista "$Modo.txt")) 'instalar as bibliotecas'
    Set-Etapa "bibliotecas-$Modo"
}

# 3. Animações
$hf = Join-Path $casa 'animacoes'; $lar = Join-Path $casa 'navegador'
if (-not (Test-Etapa 'animacoes')) {
    Write-Output '[3/5] Animações (HyperFrames, GSAP e navegador próprio)'
    New-Item -ItemType Directory -Force -Path $hf, $lar | Out-Null
    Copy-Item -LiteralPath (Join-Path $lista 'package.json'), (Join-Path $lista 'package-lock.json') -Destination $hf -Force
    $env:PATH = (Join-Path $casa 'node') + ';' + (Join-Path $casa 'ffmpeg\bin') + ';' + $env:PATH
    $env:npm_config_cache = Join-Path $casa 'baixados\npm'; $env:npm_config_update_notifier = 'false'
    $env:HYPERFRAMES_NO_TELEMETRY = '1'; $env:DO_NOT_TRACK = '1'; $env:PUPPETEER_SKIP_DOWNLOAD = '1'
    Push-Location -LiteralPath $hf
    try { Invoke-Passo $node @((Join-Path $casa 'node\node_modules\npm\bin\npm-cli.js'), 'ci', '--no-audit', '--no-fund') 'instalar o HyperFrames' } finally { Pop-Location }
    $perfil = $env:USERPROFILE; $env:USERPROFILE = $lar
    try { Invoke-Passo $node @((Join-Path $hf 'node_modules\hyperframes\bin\hyperframes.mjs'), 'browser', 'ensure') 'baixar o navegador das animações' } finally { $env:USERPROFILE = $perfil }
    Set-Etapa 'animacoes'
}

# 4. Modelos de inteligência artificial
$baixar = @($itens.modelos | Where-Object { $_.modo -eq 'todos' -or $_.modo -eq $Modo }); $n = 0
foreach ($m in $baixar) {
    $n++; $destino = Join-Path $casa $m.destino
    if (-not (Test-Path -LiteralPath $destino)) { if ($m.mb -ge 1) { Write-Output "[4/5] Modelo $n de $($baixar.Count) ($([math]::Round($m.mb)) MB)" }; Get-Arquivo $m.url $destino $m.sha256 $m.mb }
}

# 5. Conferência
Write-Output '[5/5] Conferindo se tudo abre'
$ficha = [ordered]@{ versao = 1; modo = $Modo; python = $python; node = $node; ffmpeg = $ffmpeg; ffprobe = (Join-Path $casa 'ffmpeg\bin\ffprobe.exe'); animacoes = $hf; navegador = $lar; modelos = (Join-Path $casa 'modelos'); placa = $d.placa; nucleos = $d.nucleos; memoria_gb = $d.memoria_gb }
$texto = $ficha | ConvertTo-Json; $prova = Join-Path $casa 'instalado.prova.json'
[IO.File]::WriteAllText($prova, $texto, (New-Object Text.UTF8Encoding $false))
$env:PYTHONUTF8 = '1'; $env:PYTHONDONTWRITEBYTECODE = '1'; $env:PYTHONNOUSERSITE = '1'; $env:EDITAR_VIDEO_FICHA = $prova
Invoke-Passo $python @((Join-Path $aqui 'ev.py'), 'conferir') 'conferir a instalação'
Remove-Item Env:EDITAR_VIDEO_FICHA
Move-Item -LiteralPath $prova -Destination (Join-Path $casa 'instalado.json') -Force
Remove-Item -LiteralPath (Join-Path $casa 'baixados') -Recurse -Force -ErrorAction SilentlyContinue
Write-Output "PRONTO: modo $Modo instalado."
exit 0
