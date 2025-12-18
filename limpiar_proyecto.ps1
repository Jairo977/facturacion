# Script de limpieza del proyecto
Write-Host "`n🧹 Limpiando proyecto..." -ForegroundColor Cyan

# Eliminar PDFs de prueba
Write-Host "Eliminando PDFs de prueba..."
Remove-Item -Path "pdf_*.pdf", "test_pdf*.pdf" -Force -ErrorAction SilentlyContinue

# Eliminar archivos Python temporales
Write-Host "Eliminando archivos Python temporales..."
Get-ChildItem -Path . -Include "__pycache__", "*.pyc", "*.pyo" -Recurse -Force | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

# Limpiar logs grandes
Write-Host "Verificando logs..."
$logFile = "logs\django.log"
if (Test-Path $logFile) {
    $logSize = (Get-Item $logFile).Length / 1MB
    if ($logSize -gt 5) {
        Clear-Content $logFile
        Write-Host "  ✅ Log limpiado (era $([math]::Round($logSize, 2)) MB)" -ForegroundColor Yellow
    } else {
        Write-Host "  ✅ Log OK ($([math]::Round($logSize, 2)) MB)" -ForegroundColor Green
    }
}

# Eliminar archivos temporales de editors
Write-Host "Eliminando archivos temporales de editores..."
Remove-Item -Path "*.tmp", "*.bak", "*.backup", "*~" -Force -ErrorAction SilentlyContinue

Write-Host "`n✅ Proyecto limpiado exitosamente!`n" -ForegroundColor Green

# Mostrar estructura final
Write-Host "Estructura del proyecto:"
Get-ChildItem -Exclude ".venv", "__pycache__", "*.pyc" | Select-Object Name, @{Name="Tamaño";Expression={if($_.PSIsContainer){"DIR"}else{"{0:N0} KB" -f ($_.Length/1KB)}}} | Format-Table -AutoSize
