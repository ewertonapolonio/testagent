# 🌐 Interface Web - Sistema de Geração de Testes

## 📱 Como Usar a Interface Web

### 1. Iniciar o Servidor

```bash
cd stktest
./start_web.sh
```

### 2. Acessar a Interface

Abra seu navegador e acesse: **http://localhost:5001**

## 🎯 Funcionalidades da Interface

### 📁 Configurações do Projeto
- **Nome do Projeto**: Define o nome do projeto iOS
- **Caminho dos Arquivos Fonte**: 
  - 🆕 **Seletor de Pasta Nativo**: Botão que abre o diálogo nativo do sistema
  - 📁 **Navegação Completa**: Acesso a qualquer pasta do sistema
  - ✏️ **Campo Manual**: Permite digitar caminho personalizado (fallback)
- **Caminho dos Testes**: Onde os testes serão salvos
- **Máximo de Arquivos por Execução**: Limite de arquivos processados por vez

### 🔑 Credenciais do StackSpot
- **Client ID**: ID do cliente no StackSpot
- **Client Secret**: Chave secreta do cliente
- **Agent ID**: ID do agente configurado
- **Base URL**: URL base da API (padrão: freemium)

### ⚙️ Controles de Execução
- **🔍 Testar Conexão**: Valida credenciais antes de executar
- **🚀 Iniciar Geração**: Inicia o processo de geração de testes
- **⏹️ Parar**: Interrompe o processo em execução

### 📊 Monitoramento em Tempo Real
- **Logs ao Vivo**: Visualização em tempo real do processo
- **Console Limpo**: Saída direta do processo de geração
- **Alertas**: Notificações de sucesso, erro ou informações

## 🎨 Interface Visual

### Design Moderno
- Interface responsiva e moderna
- Gradientes e animações suaves
- Cores intuitivas (verde para sucesso, vermelho para erro)
- Layout limpo e organizado

### Experiência do Usuário
- Formulários intuitivos com validação
- Feedback visual imediato
- Logs com timestamp
- Estatísticas em cards visuais

## 🔧 Tecnologias Utilizadas

### Frontend
- **HTML5**: Estrutura semântica
- **CSS3**: Estilos modernos com gradientes e animações
- **JavaScript**: Interatividade e comunicação com o servidor
- **Server-Sent Events (SSE)**: Atualizações em tempo real

### Backend
- **Flask**: Framework web Python
- **Flask-CORS**: Suporte a CORS
- **Threading**: Execução assíncrona do processo
- **Queue**: Comunicação entre threads

## 📋 Fluxo de Uso

1. **Configurar Projeto**: Preencher informações do projeto
2. **Configurar Credenciais**: Inserir dados do StackSpot
3. **Testar Conexão**: Validar configurações
4. **Iniciar Geração**: Executar processo
5. **Monitorar Progresso**: Acompanhar logs e estatísticas
6. **Verificar Resultados**: Analisar testes gerados

## 🚀 Vantagens da Interface Web

### Facilidade de Uso
- Interface gráfica intuitiva
- Não requer conhecimento de linha de comando
- Configuração visual das opções

### Monitoramento Avançado
- Logs em tempo real
- Estatísticas visuais
- Controle de execução

### Flexibilidade
- Pode ser usada remotamente
- Interface responsiva para mobile
- Fácil de compartilhar com equipe

## 🔒 Segurança

- Credenciais não são expostas na interface
- Comunicação segura com o servidor
- Validação de entrada nos formulários
- Controle de acesso local

## 🛠️ Manutenção

### Logs do Servidor
- Logs detalhados no console
- Tratamento de erros robusto
- Monitoramento de recursos

### Atualizações
- Interface facilmente customizável
- Código modular e bem estruturado
- Fácil adição de novas funcionalidades
