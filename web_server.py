#!/usr/bin/env python3

import os
import json
import threading
import time
import subprocess
import signal
import queue
from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
from helpers import authenticate, agent_request
from config import validate_config

app = Flask(__name__)
CORS(app)

# Variáveis globais para controle do processo
current_process = None
is_running = False
log_queue = queue.Queue()
process_stats = {
    'total_files': 0,
    'class_files': 0,
    'tests_created': 0,
    'tests_skipped': 0
}

def log_message(message):
    """Adiciona timestamp à mensagem de log"""
    timestamp = time.strftime("%H:%M:%S")
    return f"[{timestamp}] {message}"

def run_test_generation(config):
    """Executa a geração de testes em uma thread separada"""
    global current_process, is_running, process_stats
    
    try:
        is_running = True
        process_stats = {'total_files': 0, 'class_files': 0, 'tests_created': 0, 'tests_skipped': 0}
        
        # Cria um arquivo .env temporário
        env_content = f"""PROJECT_NAME={config['projectName']}
SOURCES_PATH={config['sourcesPath']}
TESTS_PATH={config['testsPath']}
MAX_FILES_PER_RUN={config['maxFiles']}
STACKSPOT_CLIENT_ID={config['clientId']}
STACKSPOT_CLIENT_SECRET={config['clientSecret']}
STACKSPOT_AGENT_ID={config['agentId']}
STACKSPOT_BASE_URL={config['baseUrl']}
"""
        
        with open('.env', 'w') as f:
            f.write(env_content)
        
        # Executa o script de geração
        current_process = subprocess.Popen(
            ['python3', 'createtests.py'],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True,
            bufsize=1
        )
        
        # Lê a saída do processo linha por linha
        for line in iter(current_process.stdout.readline, ''):
            if not is_running:
                break
                
            line = line.strip()
            if line:
                # Atualiza estatísticas baseado na saída
                if "Total de arquivos Swift analisados:" in line:
                    try:
                        process_stats['total_files'] = int(line.split(':')[1].strip())
                    except:
                        pass
                elif "Arquivos com classes encontrados:" in line:
                    try:
                        process_stats['class_files'] = int(line.split(':')[1].strip())
                    except:
                        pass
                elif "Testes criados:" in line:
                    try:
                        process_stats['tests_created'] = int(line.split(':')[1].strip())
                    except:
                        pass
                elif "Testes pulados" in line:
                    try:
                        process_stats['tests_skipped'] = int(line.split(':')[1].strip())
                    except:
                        pass
                
                # Adiciona log à fila
                log_queue.put({'type': 'log', 'message': line})
        
        current_process.wait()
        
        if is_running:
            log_queue.put({'type': 'complete', 'message': 'Processo concluído com sucesso!'})
        else:
            log_queue.put({'type': 'stopped', 'message': 'Processo interrompido pelo usuário'})
            
    except Exception as e:
        log_queue.put({'type': 'error', 'message': f'Erro: {str(e)}'})
    finally:
        is_running = False
        current_process = None

@app.route('/')
def index():
    """Página principal"""
    return render_template('index.html')

@app.route('/get-config', methods=['GET'])
def get_config():
    """Retorna configurações salvas"""
    try:
        if os.path.exists('.env'):
            config = {}
            with open('.env', 'r') as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        config[key] = value
            return jsonify({'success': True, 'config': config})
        else:
            return jsonify({'success': False, 'error': 'Arquivo .env não encontrado'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})


@app.route('/test-connection', methods=['POST'])
def test_connection():
    """Testa a conexão com o StackSpot"""
    try:
        config = request.json
        
        # Valida configurações
        if not all([config.get('clientId'), config.get('clientSecret'), config.get('agentId')]):
            return jsonify({'success': False, 'error': 'Credenciais incompletas'})
        
        # Testa autenticação
        access_token = authenticate(config['clientId'], config['clientSecret'])
        
        # Testa agente
        agent_url = f"{config['baseUrl']}/{config['agentId']}/chat"
        test_prompt = """
Analise o seguinte arquivo Swift e crie testes unitários:

ARQUIVO: TestFile.swift
CONTEÚDO:
class TestClass {
    func testMethod() -> String {
        return "Hello World"
    }
}
"""
        
        response = agent_request(test_prompt, agent_url, access_token)
        json.loads(response)  # Valida se é JSON válido
        
        return jsonify({'success': True, 'message': 'Conexão testada com sucesso'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/start-generation', methods=['POST'])
def start_generation():
    """Inicia a geração de testes"""
    global is_running
    
    if is_running:
        return jsonify({'success': False, 'error': 'Geração já está em execução'})
    
    try:
        config = request.json
        
        # Valida configurações
        if not all([config.get('clientId'), config.get('clientSecret'), config.get('agentId')]):
            return jsonify({'success': False, 'error': 'Credenciais incompletas'})
        
        # Inicia o processo em uma thread separada
        thread = threading.Thread(target=run_test_generation, args=(config,))
        thread.daemon = True
        thread.start()
        
        return jsonify({'success': True, 'message': 'Geração iniciada'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/stop-generation', methods=['POST'])
def stop_generation():
    """Para a geração de testes"""
    global current_process, is_running
    
    try:
        is_running = False
        
        if current_process:
            current_process.terminate()
            current_process = None
        
        return jsonify({'success': True, 'message': 'Geração interrompida'})
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/stream')
def stream():
    """Stream de eventos Server-Sent Events"""
    def generate():
        global is_running, process_stats, log_queue
        
        while True:
            try:
                # Verifica se há logs na fila
                try:
                    log_data = log_queue.get(timeout=1)
                    yield f"data: {json.dumps(log_data)}\n\n"
                    
                    # Se for um evento de finalização, para o loop
                    if log_data['type'] in ['complete', 'stopped', 'error']:
                        break
                        
                except queue.Empty:
                    # Se não há logs, envia estatísticas atualizadas
                    if is_running:
                        yield f"data: {json.dumps({'type': 'stats', 'data': process_stats})}\n\n"
                    else:
                        # Se não está rodando e não há logs, para o loop
                        break
                        
            except Exception as e:
                yield f"data: {json.dumps({'type': 'error', 'message': f'Erro no stream: {str(e)}'})}\n\n"
                break
    
    return Response(generate(), mimetype='text/event-stream')

@app.route('/status')
def status():
    """Retorna status atual do sistema"""
    return jsonify({
        'is_running': is_running,
        'stats': process_stats
    })

if __name__ == '__main__':
    print("🌐 Iniciando servidor web...")
    print("📱 Acesse: http://localhost:5000")
    print("🛑 Para parar: Ctrl+C")
    
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)
