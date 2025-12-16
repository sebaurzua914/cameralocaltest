@echo off
echo ========================================
echo   INSTALADOR DVR SCANNER
echo ========================================
echo.

REM Verificar si estamos en la carpeta correcta
if not exist "package.json" (
    echo ERROR: package.json no encontrado
    echo.
    echo Asegurate de que todos estos archivos esten en la carpeta:
    echo - package.json
    echo - network-scanner.js
    echo - standalone-scanner.js
    echo - cli-scanner.js
    echo - scanner-client.html
    echo - ejemplo-integracion.html
    echo - scan.ps1
    echo - scan.sh
    echo.
    echo Presiona cualquier tecla para cerrar...
    pause >nul
    exit /b 1
)

echo [1/3] Verificando Node.js...
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js no esta instalado
    echo.
    echo Descarga e instala Node.js desde: https://nodejs.org/
    echo.
    pause
    exit /b 1
)
echo OK - Node.js instalado
echo.

echo [2/3] Instalando dependencias...
call npm install
if errorlevel 1 (
    echo.
    echo ERROR: Fallo la instalacion de dependencias
    pause
    exit /b 1
)
echo.

echo [3/3] Verificando instalacion...
if exist "node_modules" (
    echo OK - Instalacion completada exitosamente
    echo.
) else (
    echo ERROR: node_modules no se creo
    pause
    exit /b 1
)

echo ========================================
echo   INSTALACION COMPLETA!
echo ========================================
echo.
echo Comandos disponibles:
echo.
echo   node standalone-scanner.js find
echo   node standalone-scanner.js interfaces
echo   .\scan.ps1 find
echo   npm start
echo.
echo Presiona cualquier tecla para buscar DVR ahora...
pause >nul

echo.
echo ========================================
echo   BUSCANDO DVR...
echo ========================================
echo.

node standalone-scanner.js find

echo.
echo Presiona cualquier tecla para salir...
pause >nul
