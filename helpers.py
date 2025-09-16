import keyring
import getpass
import requests
import time
import json
import os
import shutil
import pandas as pd
from io import StringIO
import csv

# Configuração do proxy (opcional, desligado por padrão)
# Para habilitar o proxy, altere USE_PROXY para True
# O proxy será configurado automaticamente usando as credenciais do keychain
USE_PROXY = False

# Configuração do proxy (apenas se USE_PROXY for True)
proxies = None
if USE_PROXY:
    # Obtém o usuário corrente 
    current_user = os.getlogin()
    # Obtém a senha do keychain
    service_name = "proxy_auth"
    # Nome do serviço no keychain
    senha = keyring.get_password(service_name, current_user)
    # Caso a senha não esteja configurada no keychain, solicita ao usuário e salva
    if senha is None:
        senha = getpass.getpass(f"Digite a senha para o usuário {current_user}: ")
        keyring.set_password(service_name, current_user, senha)

    # Proxies
    http_proxy = f"http://{current_user}:{senha}@site:8080"
    proxies = {
        "http": http_proxy
    }

def make_request(method, url, access_token, headers=None, data=None, params=None, files=None, use_dumps=False, ignore_auth=False, stream=False):
    if headers is None:
        headers = {}
    if not ignore_auth:
        headers["Authorization"] = f"Bearer {access_token}"
    
    # Usa proxy apenas se estiver configurado
    request_proxies = proxies if USE_PROXY else None
    
    if use_dumps and data is not None:
        response = requests.request(
            method, url, headers=headers, json=data, params=params, files=files, stream=stream, proxies=request_proxies
        )
    else:
        response = requests.request(
            method, url, headers=headers, data=data, params=params, files=files, stream=stream, proxies=request_proxies
        )
    response.raise_for_status()
    return response

def agent_request(input_data, ag_url, access_token):
    data = {
        "streaming": True,
        "user_prompt": input_data,
        "stackspot_knowledge": False,
        "return_ks_in_response": False
    }
    response = make_request(
        method="POST", url=ag_url,
        access_token=access_token,
        headers={"Content-Type": "application/json"}, data=data, use_dumps=True, stream=True
    )
    result = ""
    for line in response.iter_lines():
        if line:
            decoded_line = line.decode('utf-8').strip()
            if decoded_line.startswith("data: "):
                json_str = decoded_line[len("data: "):]
                try:
                    chunk = json.loads(json_str)
                    # Concatenando o campo 'message'
                    if isinstance(chunk, dict) and 'message' in chunk:
                        result += chunk['message']
                except Exception:
                    pass  # Ignora linhas que não são JSON válidos
    return result

# Função para criar execução de quick command 
def create_quick_command_execution(input_data, quick_command_url, access_token):
    print('Criando quick-command...')
    quick_command_headers = {"Content-Type": "application/json"}
    quick_command_data = json.dumps({"input_data": input_data})
    quick_command_response = make_request("POST", quick_command_url, access_token, headers=quick_command_headers, data=quick_command_data)
    print('Quick-command criado!')
    return quick_command_response.text.replace('"', '')

# Função para acompanhar execução de quick command 
def track_quick_command_execution(conversation_id, access_token):
    track_execution_url = f"https://genai-code-buddy-api.stackspot.com/v1/quick-commands/callback/{conversation_id}"
    while True:
        print(f'Rastreando quick-command id {conversation_id}...')
        time.sleep(10)
        track_execution_response = make_request("GET", track_execution_url, access_token)
        status = track_execution_response.json().get("progress").get("status")
        if status == "COMPLETED":
            print("Quick command executado!")
            return track_execution_response.json().get("result")

def create_knowledge_object(access_token, ks_slug, file_name, expiration=600):
    create_knowledge_url = "https://genai-code-buddy-api.stackspot.com/v1/file-upload/form"
    create_knowledge_headers = {
        "Content-Type": "application/json"
    }
    create_knowledge_data = {
        "file_name": file_name,
        "target_id": ks_slug,
        "target_type": "KNOWLEDGE_SOURCE",
        "expiration": expiration
    }
    return make_request("POST", create_knowledge_url, access_token, headers=create_knowledge_headers, data=create_knowledge_data, use_dumps=True).json()

def send_knowledge_object(access_token, upload_url, form_data, file_path):
    send_knowledge_files = {
        "key": form_data["key"],
        "x-amz-algorithm": form_data["x-amz-algorithm"],
        "x-amz-credential": form_data["x-amz-credential"],
        "x-amz-date": form_data["x-amz-date"],
        "x-amz-security-token": form_data["x-amz-security-token"],
        "policy": form_data["policy"],
        "x-amz-signature": form_data["x-amz-signature"],
        "file": open(file_path, "rb")
    }
    return make_request("POST", upload_url, access_token, files=send_knowledge_files, ignore_auth=True)

def send_knowledge_batch(access_token, ks_slug, file_path):
    send_knowledge_batch_url = f"https://genai-code-buddy-api.stackspot.com/v1/knowledge-sources/{ks_slug}/objects/batch"
    send_knowledge_batch_files = {
        "objects_zip": open(file_path, "rb")
    }
    send_knowledge_batch_params = {
        "auto-delete": "true"
    }
    return make_request("POST", send_knowledge_batch_url, access_token, params=send_knowledge_batch_params, files=send_knowledge_batch_files)

def get_upload_status(access_token, upload_id):
    upload_status_url = f"https://genai-code-buddy-api.stackspot.com/v1/file-upload/{upload_id}"
    return make_request("GET", upload_status_url, access_token).json()

def delete_all_knowledge_objects(access_token, ks_slug):
    delete_all_knowledge_url = f"https://genai-code-buddy-api.stackspot.com/v1/knowledge-sources/{ks_slug}/objects"
    return make_request("DELETE", delete_all_knowledge_url, access_token)

def delete_standalone_knowledge_objects(access_token, ks_slug):
    delete_standalone_knowledge_url = f"https://genai-code-buddy-api.stackspot.com/v1/knowledge-sources/{ks_slug}/objects?standalone=true"
    return make_request("DELETE", delete_standalone_knowledge_url, access_token)

def delete_uploaded_knowledge_objects(access_token, ks_slug):
    delete_uploaded_knowledge_url = f"https://genai-code-buddy-api.stackspot.com/v1/knowledge-sources/{ks_slug}/objects?standalone=false"
    return make_request("DELETE", delete_uploaded_knowledge_url, access_token)

def authenticate(client_id, client_secret):
    # Autenticação
    print("Autenticando...")
    auth_url = "https://idm.stackspot.com/stackspot-freemium/oidc/oauth/token"
    auth_headers = {"Content-Type": "application/x-www-form-urlencoded"}
    auth_data = {
        "client_id": client_id,
        "grant_type": "client_credentials",
        "client_secret": client_secret
    }
    # Usa proxy apenas se estiver configurado
    auth_proxies = proxies if USE_PROXY else None
    auth_response = requests.post(auth_url, headers=auth_headers, data=auth_data, proxies=auth_proxies)
    auth_response.raise_for_status()
    print("Autenticado!")
    return auth_response.json().get("access_token")

def write_text_to_temp_file(name, text):
    if not os.path.exists("./temp"):
        os.makedirs("./temp")
    with open("./temp/" + name, 'w') as file:
        file.write(text)

def write_text_to_path(text, basepath, name):
    if not os.path.exists(basepath):
        os.makedirs(basepath)
    with open(basepath + name, 'w') as file:
        file.write(text)

def delete_file(name):
    if os.path.exists("./temp/" + name):
        os.remove("./temp/" + name)
    else:
        print(f"O arquivo {name} não existe.")

def delete_temp_folder():
    output_folder = "./temp"
    if os.path.exists(output_folder):
        shutil.rmtree(output_folder)
    else:
        print('A pasta de saída não existe.')

def get_csv_string_from_xlsx(file_path):
    xls = pd.ExcelFile(file_path)
    dataframes = {sheet_name: xls.parse(sheet_name) for sheet_name in xls.sheet_names}
    for key in dataframes:
        csv_buffer = StringIO()
        dataframes[key].to_csv(csv_buffer)
        csv_string = csv_buffer.getvalue()
    return csv_string
