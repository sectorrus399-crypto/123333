@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================
echo   POLIKLINIKA — запуск бота
echo ========================================
echo.
py -m pip install -r requirements.txt -q
echo.
echo Запуск бота...
py bot.py
echo.
echo Бот остановлен. Нажмите любую клавишу...
pause >nul
