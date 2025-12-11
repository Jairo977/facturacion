@echo off
REM Script para iniciar el servidor de facturación
REM Copia este archivo a tu escritorio y ejecutalo con doble click

cd /d "C:\Users\Dell\Documents\trae_projects\Facturas"
if not exist .venv\Scripts\activate.bat (
    echo Error: No se encuentra el entorno virtual
    echo Ejecuta: python -m venv .venv
    pause
    exit /b 1
)

call .venv\Scripts\activate.bat
echo Iniciando servidor...
echo Accesible desde: http://127.0.0.1:8000/ y http://192.168.100.67:8000/
waitress-serve --listen=0.0.0.0:8000 facturas.wsgi:application