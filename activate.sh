#!/bin/bash

# Script para ativar o ambiente virtual Python
echo "🐍 Ativando ambiente virtual Python..."

# Verifica se o ambiente virtual existe
if [ ! -d "venv" ]; then
    echo "❌ Ambiente virtual não encontrado. Execute primeiro:"
    echo "   python3 -m venv venv"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Ativa o ambiente virtual
source venv/bin/activate

echo "✅ Ambiente virtual ativado!"
echo "📦 Pacotes instalados:"
pip list | grep -E "(requests|keyring|pandas|openpyxl)"

echo ""
echo "🚀 Para executar o script de geração de testes:"
echo "   python3 createtests.py"
echo ""
echo "📝 Configure o arquivo .env com suas credenciais do StackSpot"
echo ""
echo "🔧 Para desativar o ambiente virtual:"
echo "   deactivate"
