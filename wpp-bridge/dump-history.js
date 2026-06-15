/**
 * Dump WhatsApp History Script
 *
 * Conecta no WhatsApp e extrai TODAS as conversas do histórico.
 * Envia cada mensagem para o backend do NEXUS.
 *
 * Uso:
 *   npm run dump        # Dump das últimas mensagens (limit 100 por chat)
 *   npm run dump-all   # Dump completo (limit 500 por chat)
 */

import { Client, LocalAuth } from 'whatsapp-web.js';
import puppeteer from 'puppeteer';
import axios from 'axios';
import { config } from 'dotenv';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __dirname = dirname(fileURLToPath(import.meta.url));
config({ path: join(__dirname, '.env') });

const BACKEND_URL = process.env.BACKEND_URL || 'http://localhost:8000';
const DUMP_ALL = process.argv.includes('--all');
const LIMIT_PER_CHAT = DUMP_ALL ? 500 : 100;

let client = null;
let stats = {
  chats: 0,
  messages: 0,
  sent: 0,
  duplicates: 0,
  errors: 0
};

async function createClient() {
  console.log('🚀 Iniciando cliente WhatsApp...');

  const browser = await puppeteer.launch({
    headless: true,
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-accelerated-2d-canvas',
      '--no-first-run',
      '--no-zygote',
      '--disable-gpu',
      '--single-process'
    ]
  });

  client = new Client({
    authStrategy: new LocalAuth({
      dataPath: join(__dirname, 'sessions')
    }),
    puppeteer: {
      browser
    }
  });

  return client;
}

async function sendToBackend(message) {
  try {
    await axios.post(`${BACKEND_URL}/api/webhooks/whatsapp-bridge/dump`, message);
    return true;
  } catch (error) {
    if (error.response?.status === 409) {
      // Duplicate
      stats.duplicates++;
      return false;
    }
    console.error(`  ❌ Erro: ${error.message}`);
    stats.errors++;
    return false;
  }
}

async function dumpChat(chat) {
  console.log(`\n💬 ${chat.name || chat.id.user}`);

  try {
    // Load messages
    const messages = await chat.fetchMessages({ limit: LIMIT_PER_CHAT });
    console.log(`   📊 ${messages.length} mensagens carregadas`);

    if (messages.length === 0) return;

    stats.chats++;

    let chatSent = 0;

    for (const msg of messages) {
      // Skip messages without body
      if (!msg.body || msg.body.trim() === '') continue;

      // Skip group messages
      if (chat.isGroup) continue;

      // Skip status messages
      if (msg.type === 'protocol' || msg.type === 'e2e_notification') continue;

      try {
        const contact = await msg.getContact();
        const fromName = contact.pushname || contact.name || 'Desconhecido';

        const payload = {
          from: msg.from,
          fromName: fromName,
          body: msg.body,
          timestamp: msg.timestamp,
          hasMedia: msg.hasMedia,
          chatId: chat.id._serialized,
          chatName: chat.name || chat.id.user,
          isGroup: chat.isGroup
        };

        const sent = await sendToBackend(payload);
        if (sent) {
          stats.sent++;
          chatSent++;
        }

        // Small delay to avoid rate limiting
        await new Promise(r => setTimeout(r, 50));

      } catch (e) {
        // Skip problematic messages
      }
    }

    console.log(`   ✅ ${chatSent} mensagens enviadas`);

  } catch (error) {
    console.error(`   ❌ Erro: ${error.message}`);
  }
}

async function runDump() {
  console.log('═══════════════════════════════════════');
  console.log('   📦 WPP HISTORY DUMP');
  console.log('═══════════════════════════════════════');
  console.log(`\n📡 Backend: ${BACKEND_URL}`);
  console.log(`📊 Modo: ${DUMP_ALL ? 'COMPLETO (500 por chat)' : 'RÁPIDO (100 por chat)'}`);
  console.log('');

  client = await createClient();

  return new Promise((resolve, reject) => {
    let retries = 0;

    client.on('ready', async () => {
      console.log('✅ WhatsApp conectado!\n');

      try {
        const chats = await client.getChats();

        // Filter out group chats and status broadcasts
        const privateChats = chats.filter(c =>
          !c.isGroup &&
          !c.id.user.includes('status') &&
          c.name !== null
        );

        console.log(`📱 Encontradas ${chats.length} conversas (${privateChats.length} privadas)`);
        console.log(`⏳ Iniciando dump de ${privateChats.length} conversas...\n`);

        for (const chat of privateChats) {
          await dumpChat(chat);
          // Small delay between chats
          await new Promise(r => setTimeout(r, 500));
        }

        // Print final stats
        console.log('\n═══════════════════════════════════════');
        console.log('   📊 RESULTADO DO DUMP');
        console.log('═══════════════════════════════════════');
        console.log(`   📁 Conversas processadas: ${stats.chats}`);
        console.log(`   📤 Mensagens enviadas:   ${stats.sent}`);
        console.log(`   ⏭️  Duplicados ignorados: ${stats.duplicates}`);
        console.log(`   ❌ Erros:                ${stats.errors}`);
        console.log('═══════════════════════════════════════\n');

        console.log('✅ Dump concluído!');
        await client.destroy();
        resolve();

      } catch (error) {
        console.error('❌ Erro durante dump:', error);
        reject(error);
      }
    });

    client.on('qr', (qr) => {
      console.log('\n📱 ESCANEIE O QR CODE PARA AUTENTICAR:\n');
      console.log(qr);
      console.log('\n');
    });

    client.on('auth_failure', (msg) => {
      console.error('❌ Falha na autenticação:', msg);
      reject(new Error('Auth failure'));
    });

    client.on('disconnected', () => {
      console.log('⚠️ Cliente desconectado');
    });

    // Initialize client
    client.initialize().catch(err => {
      console.error('❌ Erro ao inicializar:', err);
      reject(err);
    });
  });
}

runDump().catch(console.error);
