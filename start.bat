@echo off
echo === Book Writer Agent ===

IF NOT EXIST "backend\.env" (
    IF EXIST ".env.example" (
        copy ".env.example" "backend\.env" >nul
        echo IMPORTANTE: Edita backend\.env y agrega tu ANTHROPIC_API_KEY
        echo.
    )
)

cd backend

IF NOT EXIST "venv" (
    echo Creando entorno virtual...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo Instalando dependencias...
pip install -r requirements.txt -q

echo.
echo Iniciando servidor en http://localhost:8000
echo Presiona Ctrl+C para detener
echo.

uvicorn main:app --reload --host 0.0.0.0 --port 8000
