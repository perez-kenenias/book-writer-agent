#!/bin/bash
echo "=== Book Writer Agent ==="

if [ ! -f "backend/.env" ]; then
  cp .env.example backend/.env
  echo "IMPORTANTE: Edita backend/.env y agrega tu ANTHROPIC_API_KEY"
  echo ""
fi

cd backend

if [ ! -d "venv" ]; then
  echo "Creando entorno virtual..."
  python3 -m venv venv
fi

source venv/bin/activate

echo "Instalando dependencias..."
pip install -r requirements.txt -q

echo ""
echo "Servidor iniciando en http://localhost:8000"
echo "Presiona Ctrl+C para detener"
echo ""

uvicorn main:app --reload --host 0.0.0.0 --port 8000
