import { useState } from 'react';
import { Settings, Key, Database, Bell, Shield, Save } from 'lucide-react';

export default function SettingsPage() {
  const [apiKey, setApiKey] = useState('');
  const [openaiKey, setOpenaiKey] = useState('');
  const [saved, setSaved] = useState(false);

  const handleSave = () => {
    // In a real app, this would save to backend
    localStorage.setItem('anthropic_api_key', apiKey);
    localStorage.setItem('openai_api_key', openaiKey);
    setSaved(true);
    setTimeout(() => setSaved(false), 3000);
  };

  return (
    <div className="p-8 max-w-3xl mx-auto">
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">Configurações</h1>
        <p className="text-gray-400">Gerencie as configurações da plataforma</p>
      </div>

      {saved && (
        <div className="mb-6 p-4 bg-green-500/20 text-green-400 rounded-lg flex items-center gap-2">
          <Settings className="w-5 h-5" />
          Configurações salvas com sucesso!
        </div>
      )}

      {/* API Keys */}
      <div className="card mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Key className="w-5 h-5 text-yellow-500" />
          API Keys
        </h2>

        <div className="space-y-4">
          <div>
            <label className="label">Anthropic API Key (Claude)</label>
            <input
              type="password"
              value={apiKey}
              onChange={(e) => setApiKey(e.target.value)}
              placeholder="sk-ant-..."
              className="input"
            />
            <p className="text-xs text-gray-500 mt-1">
              Obtém sua key em: console.anthropic.com
            </p>
          </div>

          <div>
            <label className="label">OpenAI API Key (Embeddings)</label>
            <input
              type="password"
              value={openaiKey}
              onChange={(e) => setOpenaiKey(e.target.value)}
              placeholder="sk-..."
              className="input"
            />
            <p className="text-xs text-gray-500 mt-1">
              Usado para gerar embeddings da base de conhecimento
            </p>
          </div>
        </div>
      </div>

      {/* Database */}
      <div className="card mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Database className="w-5 h-5 text-blue-500" />
          Banco de Dados
        </h2>

        <div className="space-y-4">
          <div>
            <label className="label">URL do PostgreSQL</label>
            <input
              type="text"
              defaultValue="postgresql://localhost:5432/nexus_agents"
              className="input"
              disabled
            />
          </div>

          <div>
            <label className="label">URL do Redis</label>
            <input
              type="text"
              defaultValue="redis://localhost:6379"
              className="input"
              disabled
            />
          </div>
        </div>
      </div>

      {/* Notifications */}
      <div className="card mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Bell className="w-5 h-5 text-purple-500" />
          Notificações
        </h2>

        <div className="space-y-3">
          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              defaultChecked
              className="w-5 h-5 rounded bg-dark-300 border-gray-600"
            />
            <span>Notificar por email quando agente precisar de atenção</span>
          </label>

          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              defaultChecked
              className="w-5 h-5 rounded bg-dark-300 border-gray-600"
            />
            <span>Mostrar alertas de erro em tempo real</span>
          </label>
        </div>
      </div>

      {/* Security */}
      <div className="card mb-6">
        <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
          <Shield className="w-5 h-5 text-green-500" />
          Segurança
        </h2>

        <div className="space-y-4">
          <div>
            <label className="label">Token de verificação de webhook</label>
            <input
              type="text"
              defaultValue="your-verify-token"
              className="input"
            />
          </div>

          <label className="flex items-center gap-3 cursor-pointer">
            <input
              type="checkbox"
              defaultChecked
              className="w-5 h-5 rounded bg-dark-300 border-gray-600"
            />
            <span>Habilitar CORS para todas as origens (desenvolvimento)</span>
          </label>
        </div>
      </div>

      {/* Save Button */}
      <div className="flex justify-end">
        <button onClick={handleSave} className="btn-primary flex items-center gap-2">
          <Save className="w-5 h-5" />
          Salvar Configurações
        </button>
      </div>
    </div>
  );
}
