# Olha o computador e diz o que falta. Não instala nem altera nada.
param([switch]$Json)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false
$aqui = Split-Path -Parent $MyInvocation.MyCommand.Path
$casa = if ($env:EDITAR_VIDEO_CASA) { $env:EDITAR_VIDEO_CASA } else { Join-Path $env:USERPROFILE '.editar-video' }
$itens = Get-Content -LiteralPath (Join-Path $aqui 'instalacao\itens.json') -Raw -Encoding UTF8 | ConvertFrom-Json

$so = Get-CimInstance Win32_OperatingSystem
$ram = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$cpu = (Get-CimInstance Win32_Processor | Select-Object -First 1)
$disco = Get-PSDrive -Name ((Split-Path -Qualifier $casa).TrimEnd(':'))
$livre = [math]::Round($disco.Free / 1GB, 1)
$arq = $env:PROCESSOR_ARCHITECTURE; if ($env:PROCESSOR_ARCHITEW6432) { $arq = $env:PROCESSOR_ARCHITEW6432 }

# Placa de vídeo
$placa = $null; $memoria = 0; $driver = 0
if (-not $env:EDITAR_VIDEO_SEM_PLACA) {
    $smi = Get-Command nvidia-smi -ErrorAction SilentlyContinue
    if ($smi) {
        try {
            $linha = @(& $smi.Source --query-gpu=name,memory.total,driver_version --format=csv,noheader,nounits)[0]
            if ($LASTEXITCODE -eq 0 -and $linha) { $p = $linha -split ',\s*'; $placa = $p[0]; $memoria = [int]$p[1]; $driver = [double](($p[2] -split '\.')[0]) }
        } catch { $placa = $null }
    }
}
$modo = 'leve'; $motivo = 'este computador não tem placa de vídeo NVIDIA'
if ($placa -and $memoria -lt 3800) { $motivo = "a placa $placa tem pouca memória (precisa de 4 GB)" }
elseif ($placa -and $driver -lt 528) { $motivo = "o driver da placa $placa está antigo. Atualize em nvidia.com/drivers para poder usar o modo completo" }
elseif ($placa -and $ram -lt 8) { $motivo = "o computador tem $ram GB de memória e o modo completo pede 8 GB" }
elseif ($placa) { $modo = 'completo'; $motivo = "encontrei a placa $placa" }

# O que já está pronto
$ficha = Join-Path $casa 'instalado.json'; $instalado = $null
if (Test-Path -LiteralPath $ficha) { $instalado = Get-Content -LiteralPath $ficha -Raw -Encoding UTF8 | ConvertFrom-Json }
$pronto = [bool]($instalado -and $instalado.python -and (Test-Path -LiteralPath $instalado.python))

function Get-Falta($m) {
    $mb = 0
    foreach ($p in $itens.programas) { if (-not (Test-Path -LiteralPath (Join-Path $casa "etapas\$($p.nome).ok"))) { $mb += $p.mb } }
    foreach ($x in $itens.modelos) { if (($x.modo -eq 'todos' -or $x.modo -eq $m) -and -not (Test-Path -LiteralPath (Join-Path $casa $x.destino))) { $mb += $x.mb } }
    if (-not (Test-Path -LiteralPath (Join-Path $casa "etapas\bibliotecas-$m.ok"))) { $mb += $(if ($m -eq 'completo') { 3500 } else { 330 }) }
    if (-not (Test-Path -LiteralPath (Join-Path $casa 'etapas\animacoes.ok'))) { $mb += 190 }
    return [math]::Round($mb / 1000, 1)
}
$falta = Get-Falta $modo; $faltaLeve = Get-Falta 'leve'
$espaco = if ($modo -eq 'completo') { 18 } else { 5 }
$problemas = @()
if ([int]$so.BuildNumber -lt 17763) { $problemas += 'O Windows é antigo demais. A skill precisa do Windows 10 (versão 1809) ou do Windows 11.' }
if ($arq -ne 'AMD64') { $problemas += "O processador é do tipo $arq. A skill só funciona em computadores Intel ou AMD de 64 bits." }
if (-not $pronto -and $livre -lt $espaco) {
    if ($modo -eq 'completo' -and $livre -ge 5) { $modo = 'leve'; $motivo = "o modo completo precisa de $espaco GB livres e o disco tem $livre GB"; $falta = $faltaLeve; $espaco = 5 }
    else { $problemas += "Falta espaço no disco: há $livre GB livres e são necessários $espaco GB. Apague ou mova arquivos e tente de novo." }
}
if ($ram -lt 6) { $problemas += "O computador tem $ram GB de memória. O mínimo é 6 GB; 8 GB ou mais é o recomendado." }
if ($pronto) { $modo = $instalado.modo; $motivo = 'é o modo que já está instalado' }

if ($Json) {
    [ordered]@{ pronto = $pronto; modo = $modo; motivo = $motivo; baixar_gb = $(if ($pronto) { 0 } else { $falta }); espaco_gb = $espaco; livre_gb = $livre; placa = $placa; memoria_gb = $ram; nucleos = $cpu.NumberOfLogicalProcessors; casa = $casa; problemas = $problemas } | ConvertTo-Json
    exit 0
}
Write-Output "Windows: $($so.Caption) | Processador: $($cpu.Name.Trim()) | Memória: $ram GB | Livre no disco: $livre GB"
Write-Output "Placa NVIDIA: $(if ($placa) { "$placa ($([math]::Round($memoria/1024)) GB)" } else { 'não encontrada' })"
Write-Output "Modo: $($modo.ToUpper()), porque $motivo."
if ($problemas.Count) { foreach ($p in $problemas) { Write-Output "PROBLEMA: $p" }; exit 2 }
if ($pronto) { Write-Output 'TUDO PRONTO: as ferramentas já estão instaladas. Pode seguir para a análise do vídeo.'; exit 0 }
Write-Output "FALTA INSTALAR: cerca de $falta GB de download, que ocupam até $espaco GB, só na pasta $casa"
if ($modo -eq 'completo') { Write-Output "Alternativa: o modo leve baixa cerca de $faltaLeve GB, processa mais rápido e tem menos efeitos." }
Write-Output 'Programas: Python, Node.js e FFmpeg em cópias próprias, WhisperX ou faster-whisper (fala), YuNet e MediaPipe (rosto e mãos), HyperFrames com GSAP e um navegador só para as animações.'
if ($modo -eq 'completo') { Write-Output 'No modo completo também: PyTorch, BEN2 (recorte da pessoa) e Depth Anything V2 Small (foto em 3D).' }
Write-Output 'Tudo é gratuito e vem dos sites oficiais. Nada fora dessa pasta é alterado. Para desinstalar, basta apagar a pasta.'
exit 0
