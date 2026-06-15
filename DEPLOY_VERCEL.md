# Deploy na Vercel - Passo a Passo

## 🌐 Frontend (React/Vite) - Vercel

### 1. Acesse https://vercel.com

### 2. Faça login
- Clique **"Sign Up"** ou **"Log In"**
- Escolha **"Continue with GitHub"**
- Autorize a Vercel a acessar seus repositórios

### 3. Importe o projeto
- Clique **"Add New..."** → **"Project"**
- Selecione **"Import Git Repository"**
- Encontre **MaxtecInovacoes/nexus-agents**
- Clique **"Import"**

### 4. Configure o projeto
Na tela de configuração:

**Project Name**: `nexus-agents` (ou outro nome)

**Framework Preset**: Vite (já detectado automaticamente)

**Root Directory**: Clique **"Edit"** e selecione `frontend`

**Build and Output Settings**:
- Build Command: `npm run build` (já preenchido)
- Output Directory: `dist` (já preenchido)
- Install Command: `npm install` (já preenchido)

**Environment Variables** (clique "Add" para cada uma):
- `VITE_API_URL` = `https://SUA-BACKEND-URL.com` (preencher depois)

### 5. Deploy
- Clique **"Deploy"**
- Aguarde 1-2 minutos
- Vai aparecer **"🎉 Congratulations!"**

### 6. URL do projeto
Sua URL será algo como: `https://nexus-agents.vercel.app`

---

## 🔧 Backend (Python) - Railway.app

O backend **NÃO pode** ir na Vercel (não suporta Python persistente). Use:

### Opção A: Railway.app (Recomendado)

1. Acesse https://railway.app
2. Login com GitHub
3. **"New Project"** → **"Deploy from GitHub"**
4. Selecione `MaxtecInovacoes/nexus-agents`
5. Configure:
   - **Root Directory**: `backend`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Adicione variáveis de ambiente:
   - `ANTHROPIC_API_KEY`
   - `ANTHROPIC_BASE_URL`
   - `ANTHROPIC_MODEL`
   - `SECRET_KEY`
   - `DATABASE_URL` (use o plugin Postgres do Railway)
7. **Deploy**

### Opção B: Render.com

1. Acesse https://render.com
2. **"New"** → **"Web Service"**
3. Conecte o GitHub
4. Selecione `nexus-agents`
5. Configure:
   - **Root Directory**: `backend`
   - **Environment**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

---

## 🔗 WPP Bridge - SEMPRE LOCAL

O WPP Bridge usa o Chrome do seu PC e **NÃO PODE** ir pra nuvem.

Ele continua rodando na sua máquina:
- Porta: 3001
- Iniciar: `cd wpp-bridge && node server.js`

---

## 🌐 Configurar o Frontend com Backend Online

Depois de subir o backend no Railway, pegue a URL dele (ex: `https://nexus-backend.up.railway.app`) e:

1. Na Vercel, vá em **Settings** → **Environment Variables**
2. Edite `VITE_API_URL` = URL do backend
3. Clique **"Deployments"** → **"Redeploy"**

---

## 📋 Checklist

- [ ] Conta na Vercel criada (login com GitHub)
- [ ] Projeto `nexus-agents` importado
- [ ] Root directory = `frontend`
- [ ] Frontend deployado com sucesso
- [ ] Conta no Railway/Render criada
- [ ] Backend deployado
- [ ] URL do backend copiada
- [ ] VITE_API_URL configurado na Vercel
- [ ] Frontend re-deployado
- [ ] WPP Bridge rodando local
- [ ] Testar tudo funcionando! 🎉
