#!/bin/bash
# ============================================
# NEXUS AGENTS - Script de Instalação para VPS
# Ubuntu 22.04 / Debian 12
# ============================================

set -e

echo "=========================================="
echo "  NEXUS AGENTS - Instalação na VPS"
echo "=========================================="
echo ""

# Cores
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Verificar se é root
if [ "$EUID" -ne 0 ]; then
    echo -e "${YELLOW}Execute como root: sudo ./install.sh${NC}"
    exit 1
fi

echo -e "${GREEN}[1/7] Atualizando sistema...${NC}"
apt update && apt upgrade -y

echo -e "${GREEN}[2/7] Instalando dependências...${NC}"
apt install -y \
    python3.11 python3.11-venv python3-pip \
    nodejs npm \
    nginx certbot python3-certbot-nginx \
    postgresql postgresql-contrib \
    redis-server \
    git curl wget

echo -e "${GREEN}[3/7] Configurando PostgreSQL...${NC}"
systemctl enable postgresql
systemctl start postgresql

# Criar banco de dados
sudo -u postgres psql << EOF
CREATE DATABASE nexus_agents;
CREATE USER nexus WITH PASSWORD 'SUA_SENHA_FORTE_AQUI';
GRANT ALL PRIVILEGES ON DATABASE nexus_agents TO nexus;
ALTER DATABASE nexus_agents OWNER TO nexus;
\q
EOF

echo -e "${GREEN}[4/7] Criando usuário do sistema...${NC}"
useradd -m -s /bin/bash nexus || true
mkdir -p /opt/nexus-agents
chown -R nexus:nexus /opt/nexus-agents

echo -e "${GREEN}[5/7] Baixando o projeto...${NC}"
cd /opt/nexus-agents
sudo -u nexus git clone https://SEU_REPOSITORIO.git . || echo "Pule se já tem os arquivos"

echo -e "${GREEN}[6/7] Configurando Backend...${NC}"
cd /opt/nexus-agents/backend
sudo -u nexus python3.11 -m venv venv
sudo -u nexus ./venv/bin/pip install --upgrade pip
sudo -u nexus ./venv/bin/pip install -r requirements.txt

echo -e "${GREEN}[7/7] Configurando Nginx...${NC}"
cat > /etc/nginx/sites-available/nexus-agents << 'EOF'
server {
    listen 80;
    server_name agentes.seunegociofralib.site;

    client_max_body_size 100M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        proxy_read_timeout 300;
        proxy_connect_timeout 300;
    }
}
EOF

ln -sf /etc/nginx/sites-available/nexus-agents /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-default/default
nginx -t

# SSL
echo -e "${YELLOW}Para ativar HTTPS, rode: certbot --nginx -d agentes.seunegociofralib.site${NC}"

# Reiniciar Nginx
systemctl enable nginx
systemctl restart nginx

echo ""
echo -e "${GREEN}=========================================="
echo "  INSTALAÇÃO CONCLUÍDA!"
echo -e "==========================================${NC}"
echo ""
echo "Próximos passos:"
echo "1. Edite /opt/nexus-agents/backend/.env com suas API keys"
echo "2. Ative SSL: certbot --nginx -d agentes.seunegociofralib.site"
echo "3. Inicie o backend: cd /opt/nexus-agents/backend && ./venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000"
echo "4. Para manter rodando, use PM2 ou systemd (veja abaixo)"
echo ""
