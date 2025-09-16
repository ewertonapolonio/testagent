import os
import json
import re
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
        print(f"Erro ao ler arquivo {file_path}: {e}")
        return False

def should_skip_file(file_name):
    """
    Verifica se deve pular certos arquivos (como AppDelegate, SceneDelegate, etc.)
    """
    return file_name in SKIP_FILES

# Autenticação
access_token = authenticate(STACKSPOT_CLIENT_ID, STACKSPOT_CLIENT_SECRET)

# Contadores para estatísticas
total_files = 0
class_files = 0
tests_created = 0
tests_skipped = 0

print(f"🚀 Iniciando análise de arquivos Swift para o projeto: {PROJECT_NAME}")
print(f"📁 Caminho dos arquivos fonte: {SOURCES_PATH}")
print(f"🔢 Processando máximo de {MAX_FILES_PER_RUN} arquivos por execução")

# Percorre a pasta sources de forma recursiva
for root, dirs, files in os.walk(SOURCES_PATH):
    for file in files:
        if file.endswith(".swift"):  # Verifica se é um arquivo Swift
            total_files += 1
            source_file_path = os.path.join(root, file)
            relative_path = os.path.relpath(root, SOURCES_PATH)
            
            # Pula arquivos que não devem ter testes
            if should_skip_file(file):
                print(f"⏭️  Pulando arquivo: {file} (arquivo do sistema)")
                continue
            
            # Verifica se o arquivo contém classes
            if not contains_classes(source_file_path):
                print(f"⏭️  Pulando arquivo: {file} (não contém classes)")
                continue
                
            class_files += 1
            
            # Limita o número de arquivos processados por execução
            if tests_created >= MAX_FILES_PER_RUN:
                print(f"🛑 Limite de {MAX_FILES_PER_RUN} arquivos atingido. Execute novamente para processar mais.")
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
                print(f"⏭️  Teste já existe para: {file}")
                tests_skipped += 1
                continue
            
            print(f"🧪 Criando arquivo de teste para: {source_file_path}")
            print(f"📊 Progresso: {tests_created + 1}/{MAX_FILES_PER_RUN} arquivos")
            
            # Lê o conteúdo do arquivo para enviar ao agente
            try:
                with open(source_file_path, 'r', encoding='utf-8') as f:
                    file_content = f.read()
                print(f"📄 Arquivo lido com sucesso ({len(file_content)} caracteres)")
            except Exception as e:
                print(f"❌ Erro ao ler arquivo {source_file_path}: {e}")
                continue
            
            # Prompt simplificado (instruções detalhadas já estão no agente)
            user_prompt = f"""
Crie testes unitários para o arquivo Swift:

ARQUIVO: {file}
CONTEÚDO:
{file_content}
"""
            
            print("🤖 Enviando prompt para o agente...")
            agent_response = agent_request(user_prompt, AGENT_URL, access_token)
            print("✅ Resposta recebida do agente")
            
            # Processa o retorno do agente (JSON)
            try:
                response_json = json.loads(agent_response)
                necessary_mocks = response_json.get("necessaryMocks", [])
                test_name = response_json.get("testName")
                test_file_content = response_json.get("testFile")
                
                # Cria os arquivos de mock necessários
                if necessary_mocks:
                    for mock in necessary_mocks:
                        mock_name = mock.get("mockName")
                        mock_content = mock.get("mockFile")
                        if mock_name and mock_content:
                            mock_path = os.path.join(mock_folder_path, mock_name)
                            write_text_to_path(mock_content, os.path.dirname(mock_path) + "/", mock_name)
                            print(f"📄 Arquivo de mock criado: {mock_path}")
                        else:
                            print(f"⚠️  Mock inválido: {mock}")
                
                # Cria o arquivo de teste
                if test_name and test_file_content:
                    write_text_to_path(test_file_content, os.path.dirname(test_file_path) + "/", test_name)
                    print(f"✅ Arquivo de teste criado: {test_file_path}")
                    tests_created += 1
                else:
                    print(f"❌ Dados de teste inválidos: testName={test_name}, testFileContent={test_file_content}")
                    
            except json.JSONDecodeError as e:
                print(f"❌ Erro ao processar a resposta do agente para o arquivo {file}")
                print(f"Resposta recebida: {agent_response}")
                print(f"Detalhes do erro: {e}")

print("\n" + "="*50)
print("📊 RESUMO DO PROCESSO:")
print(f"📁 Total de arquivos Swift analisados: {total_files}")
print(f"🏗️  Arquivos com classes encontrados: {class_files}")
print(f"✅ Testes criados: {tests_created}")
print(f"⏭️  Testes pulados (já existiam): {tests_skipped}")
print("="*50)
print("🎉 Processo concluído!")