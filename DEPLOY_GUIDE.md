# Guia de Deploy - agentes.seunegociofralib.site

## Pré-requisitos

- VPS com Ubuntu 22.04 (ou Debian 12)
- Domínio: `seunegociofralib.site`
- Acesso SSH root ou sudo
- 2GB RAM mínimo (4GB recomendado)

---

## Passo 1: Configurar DNS

No painel do seu domínio (onde você gerencia DNS):

```
Criar registro:
  Tipo: A
  Nome: agentes
  Valor: IP_DA_SUA_VPS
  TTL: 3600
```

Aguarde 5-30 minutos para propagação.

---

## Passo 2: Transferir arquivos para VPS

Opção A - Git (se usar repositório):
```bash
ssh usuario@IP_DA_VPS
cd /opt
git clone https://seu-repo.git nexus-agents
```

Opção B - SCP (upload direto):
```bash
# Deu sua máquina:
scp -r ~/Desktop/nexus-agents/* usuario@IP_DA_VPS:/opt/nexus-agents/
```

---

## Passo 3: Rodar script de instalação

```bash
ssh usuario@IP_DA_VPS
cd /opt/nexus-agents
chmod +x install-vps.sh
sudo ./install-vps.sh
```

---

## Passo 4: Configurar variáveis de ambiente

```bash
cd /opt/nexus-agents/backend
cp .env.production .env
nano .env
# Edite com suas API keys
```

** IMPORTANTE: Preencha:**
- `ANTHROPIC_API_KEY` - sua key da Anthropic
- `OPENAI_API_KEY` - sua key da OpenAI
- `SECRET_KEY` - gere com: `openssl rand -hex 32`
- `DATABASE_URL` - senha do PostgreSQL

---

## Passo 5: Ativar SSL (HTTPS)

```bash
sudo certbot --nginx -d agentes.seunegociofralib.site
# Siga as instruções na tela
# Digite email
# Aceite termos
# Escolha redirecionar HTTP para HTTPS
```

---

## Passo 6: Criar serviço systemd (inicialização automática)

```bash
sudo cp /opt/nexus-agents/nexus-agents.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable nexus-agents
sudo systemctl start nexus-agents

# Verificar status:
sudo systemctl status nexus-agents
```

---

## Passo 7: Testar

```bash
# Verificar se API está rodando:
curl https://agentes.seunegociofralib.site/

# Verificar docs:
curl https://agentes.seunegociofralib.site/docs
```

---

## Comandos Úteis

```bash
# Reiniciar API
sudo systemctl restart nexus-agents

# Ver logs
sudo journalctl -u nexus-agents -f

# Parar API
sudo systemctl stop nexus-agents

# Reiniciar Nginx
sudo systemctl restart nginx
```

---

## Estrutura Final

```
VPS: agentes.seunegociofralib.site
├── Frontend: https://agentes.seunegociofralib.site (pode ser estático no Nginx)
├── API: http://localhost:8000 (proxy Nginx)
├── Banco: PostgreSQL localhost
└── SSL: Let's Encrypt ativo
```

---

## Para o Frontend (React)

O frontend precisa ser buildado e servido:

```bash
cd /opt/nexus-agents/frontend

# Buildar
npm install
npm run build

# Ou servir direto do Nginx
# Copie dist/ para /var/www/html/
```

Ou use o **Vercel** para o frontend (deploy automático):
```bash
npm i -g vercel
vercel --prod
```
Configure `VITE_API_URL=https://agentes.seunegociofralib.site`

---

## Problemas Comuns

### "Connection refused"
```bash
sudo systemctl status nexus-agents
# Verifique se está rodando
```

### "Database connection failed"
```bash
sudo -u postgres psql -c "SELECT 1"
# Testa PostgreSQL
```

### "SSL certificate error"
```bash
sudo certbot --nginx -d agentes.seunegociofralib.site --force-renewal
```
