# Nexus Agents

Plataforma completa de agentes de IA para atendimento, vendas e automação.

## Características

- **Dashboard Completo**: Gerencie todos os agentes em uma interface moderna
- **Agentes Personalizados**: Crie agentes para diferentes nichos (vendas, suporte, atendimento)
- **Sistema de Memória**: Agentes que aprendem com interações passadas
- **Base de Conhecimento (RAG)**: Upload de documentos para consulta contextual
- **Integrações**: Slack, WhatsApp, Discord, Telegram
- **API REST**: Integre com outros sistemas

## Quick Start

### 1. Clone o repositório

```bash
git clone <repo-url>
cd nexus-agents
```

### 2. Configure as variáveis de ambiente

```bash
cp backend/.env.example backend/.env
# Edite o .env e adicione suas chaves de API
```

### 3. Inicie com Docker

```bash
docker-compose up -d
```

### 4. Acesse

- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **Docs**: http://localhost:8000/docs

## Desenvolvimento Local

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Estrutura

```
nexus-agents/
├── backend/           # API FastAPI
│   ├── app/
│   │   ├── agents/   # Sistema de agentes
│   │   ├── api/      # Rotas da API
│   │   ├── integrations/  # Integrações
│   │   ├── knowledge/     # RAG
│   │   └── models/   # Modelos BD
│   └── requirements.txt
├── frontend/         # Dashboard React
│   └── src/
│       ├── components/
│       ├── pages/
│       └── services/
└── docker-compose.yml
```

## API Endpoints

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | /api/agents | Listar agentes |
| POST | /api/agents | Criar agente |
| GET | /api/agents/{id} | Detalhes do agente |
| PUT | /api/agents/{id} | Atualizar agente |
| DELETE | /api/agents/{id} | Deletar agente |
| POST | /api/agents/{id}/chat | Chat com agente |
| POST | /api/knowledge/upload | Upload documento |
| GET | /api/memory/search | Buscar memórias |

## Criar um Agente

```python
POST /api/agents
{
    "name": "Agente de Vendas",
    "niche": "vendas",
    "system_prompt": "Você é um vendedor especializado...",
    "tools": ["websearch", "calculator"],
    "integrations": ["slack", "whatsapp"]
}
```

## Tecnologias

- **Backend**: FastAPI, Python 3.11+
- **Frontend**: React, TypeScript, TailwindCSS
- **Database**: PostgreSQL, ChromaDB
- **Cache**: Redis
- **AI**: Anthropic Claude, OpenAI

## Licença

MIT
