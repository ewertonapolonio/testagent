import os
import json
import re
import sys
from helpers import (
    authenticate,
    agent_request,
    write_text_to_path,
)
from config import (
    PROJECT_NAME,
    SOURCES_PATH,
    TESTS_PATH,
    MOCKS_PATH,
    STACKSPOT_CLIENT_ID,
    STACKSPOT_CLIENT_SECRET,
    AGENT_URL,
    MAX_FILES_PER_RUN,
    SKIP_FILES,
    validate_config
)

# Validação das configurações
if not validate_config():
    exit(1)

def log_print(message):
    """Função para print com flush automático para logs em tempo real"""
    print(message)
    sys.stdout.flush()

def contains_classes(file_path):
    """
    Verifica se um arquivo Swift contém classes (não apenas protocolos, enums ou structs simples)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Remove comentários para evitar falsos positivos
        content = re.sub(r'//.*?\n', '\n', content)
        content = re.sub(r'/\*.*?\*/', '', content, flags=re.DOTALL)
        
        # Verifica se contém classes
        class_pattern = r'\bclass\s+\w+'
        if re.search(class_pattern, content):
            return True
            
        return False
    except Exception as e:
        log_print(f"Erro ao ler arquivo {file_path}: {e}")
        return False

def should_skip_file(file_name):
    """
    Verifica se deve pular certos arquivos (como AppDelegate, SceneDelegate, etc.)
    """
    return file_name in SKIP_FILES

def is_valid_swift_file(file_name):
    """
    Verifica se é um arquivo Swift válido (não é arquivo de metadados do macOS)
    """
    # Filtra arquivos de metadados do macOS que começam com "._"
    if file_name.startswith("._"):
        return False
    
    # Filtra arquivos de sistema do macOS
    if file_name.startswith(".DS_Store"):
        return False
    
    # Filtra arquivos ocultos
    if file_name.startswith("."):
        return False
    
    return True

def is_readable_swift_file(file_path):
    """
    Verifica se o arquivo pode ser lido como texto UTF-8
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            # Tenta ler apenas os primeiros 100 caracteres para verificar se é texto válido
            f.read(100)
        return True
    except (UnicodeDecodeError, PermissionError, FileNotFoundError):
        return False

# Autenticação
access_token = authenticate(STACKSPOT_CLIENT_ID, STACKSPOT_CLIENT_SECRET)

# Contadores para estatísticas
total_files = 0
class_files = 0
tests_created = 0
tests_skipped = 0

log_print(f"🚀 Iniciando análise de arquivos Swift para o projeto: {PROJECT_NAME}")
log_print(f"📁 Caminho dos arquivos fonte: {SOURCES_PATH}")
log_print(f"🔢 Processando máximo de {MAX_FILES_PER_RUN} arquivos por execução")

# Percorre a pasta sources de forma recursiva
log_print("🔍 Iniciando varredura de arquivos Swift...")
for root, dirs, files in os.walk(SOURCES_PATH):
    for file in files:
        if file.endswith(".swift"):  # Verifica se é um arquivo Swift
            # Verifica se é um arquivo Swift válido (não é metadados do macOS)
            if not is_valid_swift_file(file):
                log_print(f"⏭️  Pulando arquivo: {file} (arquivo de metadados do macOS)")
                continue
                
            total_files += 1
            source_file_path = os.path.join(root, file)
            relative_path = os.path.relpath(root, SOURCES_PATH)
            
            # Log de progresso a cada 5 arquivos analisados
            if total_files % 5 == 0:
                log_print(f"📊 Arquivos Swift encontrados até agora: {total_files}")
            
            # Pula arquivos que não devem ter testes
            if should_skip_file(file):
                log_print(f"⏭️  Pulando arquivo: {file} (arquivo do sistema)")
                continue
            
            # Verifica se o arquivo pode ser lido como texto UTF-8
            if not is_readable_swift_file(source_file_path):
                log_print(f"⏭️  Pulando arquivo: {file} (não é um arquivo de texto válido)")
                continue
            
            # Verifica se o arquivo contém classes
            if not contains_classes(source_file_path):
                log_print(f"⏭️  Pulando arquivo: {file} (não contém classes)")
                continue
                
            class_files += 1
            
            # Limita o número de arquivos processados por execução
            if tests_created >= MAX_FILES_PER_RUN:
                log_print(f"🛑 Limite de {MAX_FILES_PER_RUN} arquivos atingido. Execute novamente para processar mais.")
                break
            
            # Caminhos para os arquivos de teste e mocks
            test_file_name = file.replace(".swift", "Tests.swift")
            test_file_path = os.path.join(TESTS_PATH, relative_path, test_file_name)
            mock_folder_path = os.path.join(MOCKS_PATH, relative_path)
            
            # Cria a estrutura de pastas na pasta ./tests e ./tests/mocks
            os.makedirs(os.path.dirname(test_file_path), exist_ok=True)
            os.makedirs(mock_folder_path, exist_ok=True)
            
            # Verifica se o arquivo de teste já existe
            if os.path.exists(test_file_path):
                log_print(f"⏭️  Teste já existe para: {file}")
                tests_skipped += 1
                continue
            
            log_print(f"🧪 Criando arquivo de teste para: {source_file_path}")
            log_print(f"📊 Progresso: {tests_created + 1}/{MAX_FILES_PER_RUN} arquivos")
            
            # Lê o conteúdo do arquivo para enviar ao agente
            try:
                with open(source_file_path, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                log_print(f"📄 Arquivo lido com sucesso ({len(file_content)} caracteres)")
            except Exception as e:
                log_print(f"❌ Erro ao ler arquivo {source_file_path}: {e}")
                continue
            
            # Prompt simplificado (instruções detalhadas já estão no agente)
            user_prompt = f"""
Crie testes unitários para o arquivo Swift:

ARQUIVO: {file}
CONTEÚDO:
{file_content}
"""
            
            log_print("🤖 Enviando prompt para o agente...")
            log_print(f"📤 Tamanho do prompt: {len(user_prompt)} caracteres")
            agent_response = agent_request(user_prompt, AGENT_URL, access_token)
            log_print("✅ Resposta recebida do agente")
            log_print(f"📥 Tamanho da resposta: {len(agent_response)} caracteres")
            
            # Processa o retorno do agente (JSON)
            try:
                log_print("🔄 Processando resposta do agente...")
                response_json = json.loads(agent_response)
                necessary_mocks = response_json.get("necessaryMocks", [])
                test_name = response_json.get("testName")
                test_file_content = response_json.get("testFile")
                log_print(f"📋 Mocks necessários: {len(necessary_mocks)}")
                log_print(f"📝 Nome do teste: {test_name}")
                
                # Cria os arquivos de mock necessários
                if necessary_mocks:
                    log_print(f"🔧 Criando {len(necessary_mocks)} arquivo(s) de mock...")
                    for i, mock in enumerate(necessary_mocks, 1):
                        mock_name = mock.get("mockName")
                        mock_content = mock.get("mockFile")
                        if mock_name and mock_content:
                            mock_path = os.path.join(mock_folder_path, mock_name)
                            write_text_to_path(mock_content, os.path.dirname(mock_path) + "/", mock_name)
                            log_print(f"📄 Mock {i}/{len(necessary_mocks)} criado: {mock_path}")
                        else:
                            log_print(f"⚠️  Mock {i}/{len(necessary_mocks)} inválido: {mock}")
                    log_print("✅ Todos os mocks foram criados")
                
                # Cria o arquivo de teste
                if test_name and test_file_content:
                    log_print("📝 Criando arquivo de teste...")
                    write_text_to_path(test_file_content, os.path.dirname(test_file_path) + "/", test_name)
                    log_print(f"✅ Arquivo de teste criado: {test_file_path}")
                    log_print(f"📊 Tamanho do arquivo de teste: {len(test_file_content)} caracteres")
                    tests_created += 1
                    log_print(f"🎯 Total de testes criados até agora: {tests_created}")
                else:
                    log_print(f"❌ Dados de teste inválidos: testName={test_name}, testFileContent={test_file_content}")
                    
            except json.JSONDecodeError as e:
                log_print(f"❌ Erro ao processar a resposta do agente para o arquivo {file}")
                log_print(f"Resposta recebida: {agent_response}")
                log_print(f"Detalhes do erro: {e}")

log_print("\n" + "="*50)
log_print("📊 RESUMO DO PROCESSO:")
log_print(f"📁 Total de arquivos Swift analisados: {total_files}")
log_print(f"🏗️  Arquivos com classes encontrados: {class_files}")
log_print(f"✅ Testes criados: {tests_created}")
log_print(f"⏭️  Testes pulados (já existiam): {tests_skipped}")
log_print("="*50)
log_print("🎉 Processo concluído!")