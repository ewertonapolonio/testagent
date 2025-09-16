"""
Configurações do Sistema de Geração de Testes
"""

import os
from dotenv import load_dotenv

# Carrega variáveis de ambiente
load_dotenv()

# Configurações do projeto
PROJECT_NAME = os.getenv("PROJECT_NAME", "MyProject")
SOURCES_PATH = os.getenv("SOURCES_PATH", "../src")
TESTS_PATH = os.getenv("TESTS_PATH", "./tests")
MOCKS_PATH = os.path.join(TESTS_PATH, "mocks")

# Configurações do StackSpot
STACKSPOT_CLIENT_ID = os.getenv("STACKSPOT_CLIENT_ID")
STACKSPOT_CLIENT_SECRET = os.getenv("STACKSPOT_CLIENT_SECRET")
STACKSPOT_AGENT_ID = os.getenv("STACKSPOT_AGENT_ID")
STACKSPOT_BASE_URL = os.getenv("STACKSPOT_BASE_URL", "https://genai-inference-app.stackspot.com/v1/agent")

# Configurações de execução
MAX_FILES_PER_RUN = int(os.getenv("MAX_FILES_PER_RUN", "3"))

# Arquivos a serem ignorados
SKIP_FILES = [
    'AppDelegate.swift',
    'SceneDelegate.swift',
    'Info.plist'
]

# Validação das variáveis obrigatórias
def validate_config():
    """Valida se todas as configurações necessárias estão presentes"""
    missing_vars = []
    
    if not STACKSPOT_CLIENT_ID:
        missing_vars.append("STACKSPOT_CLIENT_ID")
    if not STACKSPOT_CLIENT_SECRET:
        missing_vars.append("STACKSPOT_CLIENT_SECRET")
    if not STACKSPOT_AGENT_ID:
        missing_vars.append("STACKSPOT_AGENT_ID")
    
    if missing_vars:
        print("❌ Erro: Variáveis de ambiente não encontradas!")
        print("📝 Crie um arquivo .env baseado no env_template.txt")
        print("🔧 Variáveis necessárias:", ", ".join(missing_vars))
        return False
    
    return True

# URL do agente
AGENT_URL = f"{STACKSPOT_BASE_URL}/{STACKSPOT_AGENT_ID}/chat" if STACKSPOT_AGENT_ID else None
