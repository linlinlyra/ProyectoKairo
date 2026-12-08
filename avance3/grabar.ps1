param(
    [ValidateSet('dqn', 'difuso_continuo', 'difuso_discreto', 'astar_perfecto', 'astar_desactualizado')]
    [string]$Metodo = 'dqn',
    [ValidateRange(1, 20)]
    [int]$Episodio = 3
)

$ErrorActionPreference = 'Stop'
$root = (Split-Path -Parent $PSScriptRoot).Replace('\', '/')
$linuxRoot = (& wsl.exe -d Ubuntu -- wslpath -a $root).Trim()
if ($LASTEXITCODE -ne 0) { throw 'No se pudo localizar el proyecto en Ubuntu WSL.' }
$variables = @('KAIRO_ESPERAR_ENTER=true', 'KAIRO_REPETIR=true')
$exchange = $null

try {
    if ($Metodo.StartsWith('astar_')) {
        $name = [guid]::NewGuid().ToString('N').Substring(0, 8)
        $exchange = "$root/resultados/demo_grabacion/astar_$name"
        $linuxExchange = "$linuxRoot/resultados/demo_grabacion/astar_$name"
        $mode = $Metodo.Substring(6)
        & wsl.exe -d Ubuntu -- env "PYTHONPATH=$linuxRoot/ros2_ws/src/kairo_control" python3 "$linuxRoot/scripts/preparar_astar.py" $linuxExchange $linuxRoot mundo_idealizado $mode 4090 20
        if ($LASTEXITCODE -ne 0) { throw 'Falló la preparación de los escenarios para A*.' }
        $matlab = Get-Command matlab.exe -ErrorAction Stop
        $batch = "addpath('$root/matlab'); servicio_astar('$exchange')"
        $process = Start-Process $matlab.Source -ArgumentList "-batch `"$batch`" -wait -logfile `"$exchange/matlab.log`"" -WindowStyle Hidden -PassThru
        Write-Host 'Esperando las rutas de MATLAB...'
        $limit = (Get-Date).AddMinutes(3)
        while (!(Test-Path -LiteralPath "$exchange/listo.json")) {
            if ($process.HasExited -or (Test-Path -LiteralPath "$exchange/error_servidor.json") -or (Get-Date) -ge $limit) {
                throw "MATLAB no dejó listo el servicio. Revisa $exchange/matlab.log"
            }
            Start-Sleep -Milliseconds 500
        }
        $variables += "KAIRO_ASTAR_INTERCAMBIO=$linuxExchange"
    }

    & wsl.exe -d Ubuntu -- env @variables bash "$linuxRoot/avance3/demostrar_wsl.sh" $Metodo $Episodio
} finally {
    if ($exchange -and (Test-Path -LiteralPath $exchange)) {
        New-Item -ItemType File -Path "$exchange/detener" -Force | Out-Null
    }
}
