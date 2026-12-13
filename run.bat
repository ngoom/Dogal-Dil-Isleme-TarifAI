
@echo off
title TarifAI - Malzeme Analiz Platformu
color 0A

cd /d "%~dp0"

echo ==========================================
echo           TARIFAI PREMIUM V2.1
echo           Terracotta Edition
echo ==========================================
echo.
echo Sistem baslatiliyor...
echo.

if not exist "venv\Scripts\python.exe" (
    echo HATA: Python ortam bulunamadi.
    pause
    exit /b 1
)

if not exist "app.py" (
    echo HATA: app.py bulunamadi.
    pause
    exit /b 1
)

start "" powershell.exe -NoProfile -WindowStyle Hidden -Command "$deadline = (Get-Date).AddSeconds(90); while ((Get-Date) -lt $deadline) { try { $r = Invoke-WebRequest -Uri 'http://localhost:8501/_stcore/health' -UseBasicParsing -TimeoutSec 2; if ($r.StatusCode -eq 200) { Start-Process 'http://localhost:8501'; break } } catch {}; Start-Sleep -Seconds 1 }"

"venv\Scripts\python.exe" -m streamlit run app.py --server.port=8501 --server.address=127.0.0.1 --server.headless=true

echo.
echo TarifAI durduruldu.
pause
