# Escáner DVR - PowerShell Script
# Uso: .\scan.ps1 [comando]

param(
    [Parameter(Position=0)]
    [string]$Command = "help",
    
    [Parameter(Position=1)]
    [string]$Parameter,
    
    [switch]$Json,
    [string]$Output
)

$colors = @{
    Reset = "`e[0m"
    Green = "`e[32m"
    Yellow = "`e[33m"
    Blue = "`e[34m"
    Red = "`e[31m"
    Cyan = "`e[36m"
    Bright = "`e[1m"
}

function Show-Banner {
    Write-Host "$($colors.Cyan)$($colors.Bright)═══════════════════════════════════════$($colors.Reset)"
    Write-Host "$($colors.Cyan)$($colors.Bright)    ESCÁNER DVR - PowerShell$($colors.Reset)"
    Write-Host "$($colors.Cyan)$($colors.Bright)═══════════════════════════════════════$($colors.Reset)`n"
}

function Show-Help {
    Write-Host @"
$($colors.Bright)COMANDOS DISPONIBLES:$($colors.Reset)

  $($colors.Green)interfaces$($colors.Reset)       Ver interfaces de red
  $($colors.Green)find$($colors.Reset)             Buscar DVRs (usa standalone, no necesita servidor)
  $($colors.Green)find-api$($colors.Reset)         Buscar DVRs (requiere servidor npm start)
  $($colors.Green)scan$($colors.Reset)             Escanear redes (requiere servidor)
  $($colors.Green)scan-ip <ip>$($colors.Reset)    Escanear IP específica
  $($colors.Green)server$($colors.Reset)           Iniciar servidor
  $($colors.Green)help$($colors.Reset)             Mostrar ayuda

$($colors.Bright)OPCIONES:$($colors.Reset)

  -Json                Salida en formato JSON
  -Output <archivo>    Guardar en archivo

$($colors.Bright)EJEMPLOS:$($colors.Reset)

  .\scan.ps1 interfaces
  .\scan.ps1 find
  .\scan.ps1 find -Output resultados.json
  .\scan.ps1 scan-ip 192.168.1.100
  .\scan.ps1 find-api -Json
  .\scan.ps1 server

$($colors.Yellow)NOTA:$($colors.Reset)
  - 'find' usa el modo standalone (no necesita servidor)
  - 'find-api' y 'scan' requieren servidor: .\scan.ps1 server
"@
}

function Start-Server {
    Write-Host "$($colors.Cyan)🚀 Iniciando servidor...`n$($colors.Reset)"
    npm start
}

Show-Banner

switch ($Command.ToLower()) {
    "interfaces" {
        Write-Host "$($colors.Cyan)📡 Detectando interfaces...$($colors.Reset)`n"
        node standalone-scanner.js interfaces
    }
    
    "find" {
        $args = @("find")
        if ($Json) { $args += "--json" }
        if ($Output) { $args += "--output", $Output }
        
        Write-Host "$($colors.Cyan)🔍 Buscando DVRs (modo standalone)...$($colors.Reset)`n"
        node standalone-scanner.js @args
    }
    
    "find-api" {
        $args = @("find")
        if ($Json) { $args += "--json" }
        if ($Output) { $args += "--output", $Output }
        
        Write-Host "$($colors.Cyan)🔍 Buscando DVRs (vía API)...$($colors.Reset)"
        Write-Host "$($colors.Yellow)⚠️  Asegúrate de que el servidor esté corriendo: .\scan.ps1 server$($colors.Reset)`n"
        node cli-scanner.js @args
    }
    
    "scan" {
        Write-Host "$($colors.Cyan)🌐 Escaneando redes...$($colors.Reset)"
        Write-Host "$($colors.Yellow)⚠️  Asegúrate de que el servidor esté corriendo: .\scan.ps1 server$($colors.Reset)`n"
        node cli-scanner.js scan
    }
    
    "scan-ip" {
        if (-not $Parameter) {
            Write-Host "$($colors.Red)❌ Debes proporcionar una IP$($colors.Reset)"
            Write-Host "Uso: .\scan.ps1 scan-ip 192.168.1.100"
            exit 1
        }
        
        Write-Host "$($colors.Cyan)🔍 Escaneando $Parameter...$($colors.Reset)`n"
        node standalone-scanner.js scan-ip $Parameter
    }
    
    "server" {
        Start-Server
    }
    
    "help" {
        Show-Help
    }
    
    default {
        Write-Host "$($colors.Red)❌ Comando desconocido: $Command$($colors.Reset)`n"
        Show-Help
    }
}
