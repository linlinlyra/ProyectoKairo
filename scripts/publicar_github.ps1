$ErrorActionPreference = 'Stop'
$origen = Split-Path -Parent $PSScriptRoot
$destino = Join-Path ([Environment]::GetFolderPath('Desktop')) 'ProyectoKairo-GitHub'
$url = 'https://github.com/linlinlyra/ProyectoKairo.git'

function Invoke-Git {
    & git @args
    if ($LASTEXITCODE -ne 0) { throw "Git fallo al ejecutar: git $args" }
}

if (!(Test-Path -LiteralPath $destino)) {
    Invoke-Git clone $url $destino
} else {
    if (!(Test-Path -LiteralPath (Join-Path $destino '.git'))) {
        throw "La carpeta $destino ya existe y no es una copia Git."
    }
    $remoto = Invoke-Git -C $destino remote get-url origin
    if ($remoto -ne $url) { throw "La carpeta de publicacion usa otro destino: $remoto" }
}

Push-Location $destino
try {
    & git rev-parse --verify --quiet HEAD | Out-Null
    if ($LASTEXITCODE -eq 1) { Invoke-Git symbolic-ref HEAD refs/heads/main }
    elseif ($LASTEXITCODE -ne 0) { throw 'No se pudo verificar la rama local.' }
    $rama = Invoke-Git symbolic-ref --short HEAD
    foreach ($campo in @('name', 'email')) {
        $valor = & git config --get "user.$campo"
        if (!$valor) {
            $etiqueta = if ($campo -eq 'name') { 'Nombre' } else { 'Correo' }
            $valor = Read-Host "$etiqueta para el commit de Git"
            if (!$valor.Trim()) { throw "Falta el dato: $etiqueta" }
            Invoke-Git config --local "user.$campo" $valor
        }
    }
    & robocopy $origen $destino /E /XJ /R:2 /W:1 /XD .git __pycache__ /XF *.pyc /NFL /NDL /NP
    if ($LASTEXITCODE -ge 8) { throw 'Fallo la copia del proyecto.' }
    Invoke-Git add --all
    & git diff --cached --quiet
    if ($LASTEXITCODE -eq 1) {
        Invoke-Git commit -m 'Actualiza el proyecto Kairo con sus modelos y resultados'
    } elseif ($LASTEXITCODE -ne 0) { throw 'Fallo la revision de los cambios.' }
    Invoke-Git push -u origin $rama
    Write-Host "Proyecto publicado en https://github.com/linlinlyra/ProyectoKairo (rama $rama)"
} finally {
    Pop-Location
}
