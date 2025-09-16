#!/usr/bin/env python3

import os
import json
from helpers import authenticate, agent_request
from config import (
    STACKSPOT_CLIENT_ID,
    STACKSPOT_CLIENT_SECRET,
    AGENT_URL,
    validate_config
)

# Validação das configurações
if not validate_config():
    exit(1)

def test_agent():
    print("🧪 Testando conexão com o agente...")
    
    # Autenticação
    access_token = authenticate(STACKSPOT_CLIENT_ID, STACKSPOT_CLIENT_SECRET)
    
    # Teste simples
    test_prompt = """
Analise o seguinte arquivo Swift e crie testes unitários:

ARQUIVO: TestFile.swift
CONTEÚDO:
class TestClass {
    func testMethod() -> String {
        return "Hello World"
    }
}

INSTRUÇÕES:
1. Crie testes apenas para as CLASSES encontradas no arquivo
2. Retorne um JSON válido com a estrutura: {"testName": "NomeTests.swift", "testFile": "conteúdo", "necessaryMocks": []}
3. Use XCTest framework
"""
    
    print("📤 Enviando prompt de teste...")
    try:
        agent_response = agent_request(test_prompt, AGENT_URL, access_token)
        print("📥 Resposta recebida:")
        print(agent_response)
        
        # Tenta fazer parse do JSON
        try:
            response_json = json.loads(agent_response)
            print("✅ JSON válido recebido!")
            print(f"Test Name: {response_json.get('testName')}")
            print(f"Has Test File: {'testFile' in response_json}")
            print(f"Mocks Count: {len(response_json.get('necessaryMocks', []))}")
        except json.JSONDecodeError as e:
            print(f"❌ Erro no JSON: {e}")
            print("Resposta bruta:")
            print(agent_response)
            
    except Exception as e:
        print(f"❌ Erro na requisição: {e}")

if __name__ == "__main__":
    test_agent()
