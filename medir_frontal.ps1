param(
    [string]$Puerto = 'COM5',
    [ValidateRange(1, 199)][int]$DistanciaCm = 20,
    [ValidateRange(-90, 90)][int]$AnguloGrados = 0
)
$ErrorActionPreference = 'Stop'
$destino = Join-Path $PSScriptRoot 'datos/sensor_frontal'
$serie = [System.IO.Ports.SerialPort]::new($Puerto, 115200)
$serie.ReadTimeout = 2000
$filas = [System.Collections.Generic.List[object]]::new()
$cultura = [Globalization.CultureInfo]::InvariantCulture
Write-Host "KAIRO - Sensor frontal - 30 mediciones en $Puerto"
Write-Host "Apaga los motores. Deja alimentados el ESP32 y los sensores."
Write-Host "Cierra el Monitor Serie y el Plotter de Arduino para liberar el puerto."
Write-Host "Coloca una cara plana a $DistanciaCm cm de las capsulas del sensor frontal."
Write-Host "Angulo entre el eje del sensor y la perpendicular a la cara: $AnguloGrados grados."
[void](Read-Host 'Cuando hayas medido y colocado la caja, pulsa Enter')
try {
    while (!$serie.IsOpen) {
        try { $serie.Open() }
        catch [UnauthorizedAccessException] {
            [void](Read-Host "Puerto ocupado. Cierra el Monitor Serie o el Plotter y pulsa Enter para reintentar")
        }
    }
    $serie.DiscardInBuffer()
    $limite = (Get-Date).AddSeconds(35)
    $ultimoMs = -1L
    while ($filas.Count -lt 30 -and (Get-Date) -lt $limite) {
        try { $linea = $serie.ReadLine().Trim() }
        catch [TimeoutException] { continue }
        $campos = $linea.Split(',')
        if ($campos.Count -ne 19 -or $campos[0] -notmatch '^\d+$') { continue }
        if ($campos[1] -ne 'S' -or $campos[17] -ne '0' -or $campos[18] -ne '0') {
            throw 'El robot debe estar detenido durante toda la medicion.'
        }
        $ms = [long]$campos[0]
        if ($ms -eq $ultimoMs) { continue }
        if ($ms -lt $ultimoMs) { throw 'El ESP32 se reinicio durante la toma. Repite el punto.' }
        $lectura = $campos[10]
        if ($lectura -notmatch '^(nan|\d+\.\d+)$') { continue }
        $ultimoMs = $ms
        $filas.Add([pscustomobject]@{
            muestra = $filas.Count+1; ms_esp32 = $ms; sensor = 'frontal'
            distancia_referencia_cm = $DistanciaCm; angulo_grados = $AnguloGrados
            lectura_m = $lectura; eco_perdido = [int]($lectura -eq 'nan')
            trama_original = $linea
        })
        Write-Host ("{0,2}/30   {1} m" -f $filas.Count,$lectura)
    }
    if ($filas.Count -lt 30) { throw "Solo llegaron $($filas.Count)/30 tramas. Comprueba el puerto, el firmware y la alimentacion y repite el punto." }
    [void][IO.Directory]::CreateDirectory($destino)
    $archivo = Join-Path $destino ('frontal_{0}cm_{1}deg_{2}.csv' -f $DistanciaCm,$AnguloGrados,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
    $filas | Export-Csv -LiteralPath $archivo -Encoding UTF8 -NoTypeInformation -NoClobber
    $validas = @($filas | Where-Object { !$_.eco_perdido })
    Write-Host "Guardado: $archivo"
    Write-Host "Ecos validos: $($validas.Count)/30. Ecos perdidos: $(30-$validas.Count)."
    if ($validas.Count) {
        $media = ($validas | ForEach-Object { 100*[double]::Parse($_.lectura_m,$cultura) } | Measure-Object -Average).Average
        Write-Host ("Media de los ecos validos: {0:F1} cm (referencia: {1} cm)." -f $media,$DistanciaCm)
    }
} finally { $serie.Dispose() }
