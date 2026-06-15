# WPP Bridge - NEXUS Agents

Bridge para conectar WhatsApp Web ao NEXUS Agents.

## Instalação

```bash
cd wpp-bridge
npm install
```

## Configuração

Edite o arquivo `.env`:

```env
BACKEND_URL=http://localhost:8000
SESSION_NAME=maxtec-atendimento
```

## Uso

### 1. Iniciar o Bridge (com webhook)

```bash
npm start
```

Isso inicia o servidor na porta 3001 e conecta ao WhatsApp.

**Endpoints disponíveis:**

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| GET | `/status` | Status da conexão |
| GET | `/chats` | Lista de conversas |
| POST | `/send` | Enviar mensagem |
| POST | `/dump-history` | Dump do histórico |

### 2. Dump do Histórico

O dump extrai TODAS as conversas do WhatsApp e salva no banco do NEXUS.

```bash
# Dump rápido (100 mensagens por conversa)
npm run dump

# Dump completo (500 mensagens por conversa)
npm run dump-all
```

**O que acontece:**

1. Conecta no WhatsApp (pode pedir QR code)
2. Carrega todas as conversas
3. Para cada conversa:
   - Carrega mensagens (limit: 100 ou 500)
   - Envia cada mensagem para o backend
   - Backend salva com deduplicação
4. Mostra relatório final

### 3. Como funciona

```
WhatsApp Web
    │
    ├──► wpp-bridge (server.js)
    │        │
    │        ├──► /dump-history (POST)
    │        │         │
    │        │         └──► Itera conversas
    │        │                    │
    │        │                    └──► /api/webhooks/whatsapp-bridge/dump
    │        │                              │
    │        │                              └──► WPPDumpService
    │        │                                        │
    │        │                                        ├──► Deduplicação
    │        │                                        ├──► Conversation
    │        │                                        └──► Message
    │
    └──► dump-history.js (script standalone)
             │
             └──► Mesmo fluxo, mas script único
```

### 4. Backend (NEXUS)

O backend precisa ter:

1. **Endpoint `/api/webhooks/whatsapp-bridge`** - Para mensagens em tempo real
2. **Endpoint `/api/webhooks/whatsapp-bridge/dump`** - Para dump em batch
3. **WPPDumpService** - Para salvar com deduplicação

## Solução de Problemas

### QR Code não aparece

O QR code é exibido no terminal. Se não aparecer:
1. Verifique se o terminal suporta Unicode
2. Tente com `node server.js` diretamente

### Sessão não persiste

O wpp-bridge usa `LocalAuth` que salva em `sessions/`. Se a pasta for deletada, será preciso escanear o QR novamente.

### Mensagens duplicadas

O sistema usa hash MD5 para deduplicar: `from:body:timestamp`. Se o WhatsApp enviar a mesma mensagem duas vezes, apenas a primeira será salva.

### "WhatsApp não conectado"

1. Verifique se o servidor está rodando: `GET /status`
2. Recicle o servidor: Ctrl+C e `npm start`

## API Reference

### POST /dump-history

Inicia o dump de todas as conversas.

**Resposta:**
```json
{
  "totalChats": 15,
  "conversations": [
    {
      "chatId": "5511988887777@c.us",
      "chatName": "João Silva",
      "messageCount": 45,
      "lastMessage": "Obrigado pela ajuda!"
    }
  ]
}
```

### GET /chats

Lista todas as conversas.

**Resposta:**
```json
[
  {
    "id": "5511988887777@c.us",
    "name": "João Silva",
    "isGroup": false,
    "unreadCount": 0
  }
]
```

### POST /send

Envia uma mensagem pelo WhatsApp.

**Body:**
```json
{
  "to": "5511988887777",
  "message": "Olá! Como posso ajudar?"
}
```
