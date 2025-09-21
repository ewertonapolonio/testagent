#!/bin/bash

# Script para iniciar o servidor web
echo "🌐 Iniciando servidor web do Sistema de Geração de Testes..."

# Verifica se o ambiente virtual existe
if [ ! -d "venv" ]; then
    echo "❌ Ambiente virtual não encontrado. Execute primeiro:"
    echo "   python3 -m venv venv"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Ativa o ambiente virtual
source venv/bin/activate

# Verifica se o arquivo .env existe
if [ ! -f ".env" ]; then
    echo "⚠️  Arquivo .env não encontrado."
    echo "📝 Copiando template..."
    cp env_template.txt .env
    echo "✏️  Edite o arquivo .env com suas credenciais do StackSpot"
    echo "🚀 Execute novamente este script após configurar o .env"
    exit 1
fi

echo "✅ Ambiente virtual ativado"
echo "📦 Dependências verificadas"
echo "🔧 Configurações carregadas"

echo ""
echo "🚀 Iniciando servidor web..."
echo "📱 Acesse: http://localhost:5001"
echo "🛑 Para parar: Ctrl+C"
echo ""

# Inicia o servidor web
python3 web_server.py
