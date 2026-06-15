import pkg from 'whatsapp-web.js';
const { Client, LocalAuth, MessageMedia } = pkg;
import puppeteer from 'puppeteer';
import express from 'express';
import axios from 'axios';
import { readFileSync, existsSync, readdirSync } from 'fs';
import { join, dirname } from 'path';
import { fileURLToPath } from 'url';
import { config } from 'dotenv';

const __dirname = dirname(fileURLToPath(import.meta.url));
config({ path: join(__dirname, '.env') });

const app = express();
app.use(express.json());

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';
const SESSION_NAME = process.env.SESSION_NAME || 'nexus-wpp';

let client = null;
let isConnected = false;

// RESTORE existing sessions on startup
async function restoreSessions() {
  const sessionsPath = join(__dirname, 'sessions');
  if (!existsSync(sessionsPath)) return;

  try {
    const dirs = readdirSync(sessionsPath);
    for (const dir of dirs) {
      console.log(`📁 Sessão encontrada: ${dir}`);
    }
  } catch (e) {
    console.log('Nenhuma sessão anterior');
  }
}

async function startClient() {
  console.log('🔄 Iniciando cliente WhatsApp...');

  // Find Chrome executable
  const chromePaths = [
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
    'C:/Program Files (x86)/Google/Chrome/Application/chrome.exe',
    join(process.env.LOCALAPPDATA || '', 'Google/Chrome/Application/chrome.exe'),
    'C:/Users/JESUS TE AMA/.cache/puppeteer/chrome/win64-127.0.6533.88/chrome-win64/chrome.exe'
  ];

  let chromePath = null;
  for (const p of chromePaths) {
    if (existsSync(p)) {
      chromePath = p;
      console.log(`✅ Chrome encontrado: ${p}`);
      break;
    }
  }

  client = new Client({
    authStrategy: new LocalAuth({
      dataPath: join(__dirname, 'sessions')
    }),
    puppeteer: {
      headless: true,
      executablePath: chromePath,
      args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage']
    }
  });

  client.on('qr', (qr) => {
    console.log('\n📱 ESCANEIE O QR CODE:\n');
    console.log(qr);
    console.log('\n⏳ Aguardando conexão...\n');
  });

  client.on('ready', async () => {
    console.log('✅ WhatsApp conectado!');
    isConnected = true;

    // Get info
    const info = client.info;
    console.log(`📱 Número: ${info?.wid?.user || 'Desconhecido'}`);
  });

  client.on('message', async (message) => {
    try {
      const chat = await message.getChat();
      const contact = await message.getContact();

      // Skip groups unless configured
      if (chat.isGroup) {
        console.log(`📢 Mensagem em grupo ignorada: ${chat.name}`);
        return;
      }

      console.log(`\n💬 Mensagem de ${contact.pushname || contact.number}:`);
      console.log(`   ${message.body.substring(0, 100)}`);

      // Forward to backend
      const payload = {
        from: message.from,
        fromName: contact.pushname || contact.number,
        body: message.body,
        timestamp: message.timestamp,
        chatId: chat.id._serialized,
        chatName: chat.name,
        hasMedia: message.hasMedia,
        botNumber: client.info?.wid?.user || ''
      };

      try {
        await axios.post(`${BACKEND_URL}/api/webhooks/whatsapp-bridge`, payload, {
          timeout: 10000
        });
        console.log('   ✅ Encaminhado para backend');
      } catch (e) {
        console.log(`   ❌ Erro ao enviar: ${e.message}`);
      }
    } catch (e) {
      console.error('Erro ao processar mensagem:', e.message);
    }
  });

  client.on('disconnected', () => {
    console.log('❌ WhatsApp desconectado!');
    isConnected = false;
  });

  await restoreSessions();
  client.initialize();
}

// Health check
app.get('/health', (req, res) => {
  res.json({
    status: 'ok',
    version: '1.1.0-bridge',
    connected: isConnected,
    uptime: process.uptime()
  });
});

// Status
app.get('/status', (req, res) => {
  res.json({
    connected: isConnected,
    session: client?.info?.wid?.user || null,
    backend: BACKEND_URL
  });
});

// Manual reconnect
app.post('/reconnect', async (req, res) => {
  try {
    if (client) {
      await client.destroy();
    }
    await startClient();
    res.json({ status: 'restarting' });
  } catch (e) {
    res.status(500).json({ error: e.message });
  }
});

// Get QR code (if not connected)
app.get('/qr', (req, res) => {
  if (isConnected) {
    res.json({ status: 'connected' });
  } else {
    res.json({ status: 'waiting', message: 'Escaneie o QR code no console' });
  }
});

const PORT = process.env.PORT || 3001;

app.listen(PORT, () => {
  console.log(`🚀 WPP Bridge rodando na porta ${PORT}`);
  console.log(`📡 Backend: ${BACKEND_URL}`);
  startClient().catch(console.error);
});
