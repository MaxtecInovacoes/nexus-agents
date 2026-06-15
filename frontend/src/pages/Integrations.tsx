import { useState, useEffect } from 'react';
import { Plug, Check, X, Plus, Trash2, RefreshCw } from 'lucide-react';
import { integrationsApi } from '@/services/api';

interface Integration {
  id: string;
  type: 'slack' | 'whatsapp' | 'discord' | 'telegram';
  name: string;
  status: 'connected' | 'disconnected' | 'error';
  config: Record<string, any>;
  created_at: string;
}

const INTEGRATION_CONFIG = {
  slack: {
    name: 'Slack',
    emoji: '💬',
    color: '#4A154B',
    fields: ['Bot Token', 'Webhook URL'],
  },
  whatsapp: {
    name: 'WhatsApp',
    emoji: '📱',
    color: '#25D366',
    fields: ['Phone Number ID', 'Access Token', 'Verify Token'],
  },
  discord: {
    name: 'Discord',
    emoji: '🎮',
    color: '#5865F2',
    fields: ['Bot Token', 'Webhook URL'],
  },
  telegram: {
    name: 'Telegram',
    emoji: '✈️',
    color: '#0088CC',
    fields: ['Bot Token'],
  },
};

export default function Integrations() {
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [showAdd, setShowAdd] = useState(false);
  const [newType, setNewType] = useState<'slack' | 'whatsapp' | 'discord' | 'telegram' | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchIntegrations();
  }, []);

  const fetchIntegrations = async () => {
    try {
      const data = await integrationsApi.list();
      setIntegrations(data);
    } catch (error) {
      console.error('Error fetching integrations:', error);
    }
  };

  const handleAdd = async () => {
    if (!newType) return;
    setLoading(true);
    try {
      // In a real app, this would open OAuth or collect credentials
      const config = INTEGRATION_CONFIG[newType];
      await integrationsApi.create({
        type: newType,
        config: {
          name: `${config.name} Integration`,
          message: 'Configure credentials in settings',
        },
      });
      setShowAdd(false);
      setNewType(null);
      fetchIntegrations();
    } catch (error) {
      console.error('Error adding integration:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (id: string) => {
    if (!confirm('Tem certeza que deseja remover esta integração?')) return;
    try {
      await integrationsApi.delete(id);
      setIntegrations(integrations.filter((i) => i.id !== id));
    } catch (error) {
      console.error('Error deleting integration:', error);
    }
  };

  const handleTest = async (id: string) => {
    try {
      const result = await integrationsApi.test(id);
      alert(result.success ? 'Conexão bem-sucedida!' : 'Falha na conexão');
      fetchIntegrations();
    } catch (error) {
      alert('Erro ao testar conexão');
    }
  };

  return (
    <div className="p-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-3xl font-bold mb-2">Integrações</h1>
          <p className="text-gray-400">Conecte seus agentes a diferentes plataformas</p>
        </div>
        <button onClick={() => setShowAdd(true)} className="btn-primary flex items-center gap-2">
          <Plus className="w-5 h-5" />
          Adicionar
        </button>
      </div>

      {/* Add Modal */}
      {showAdd && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-dark-200 rounded-xl p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Adicionar Integração</h2>
            <div className="grid grid-cols-2 gap-3 mb-4">
              {(Object.keys(INTEGRATION_CONFIG) as Array<keyof typeof INTEGRATION_CONFIG>).map((type) => {
                const config = INTEGRATION_CONFIG[type];
                return (
                  <button
                    key={type}
                    onClick={() => setNewType(type)}
                    className={`p-4 rounded-lg border text-center transition-all ${
                      newType === type
                        ? 'border-primary-500 bg-primary-500/10'
                        : 'border-gray-700 hover:border-gray-600'
                    }`}
                  >
                    <div className="text-3xl mb-2">{config.emoji}</div>
                    <div className="font-medium">{config.name}</div>
                  </button>
                );
              })}
            </div>
            <div className="flex gap-3">
              <button onClick={handleAdd} disabled={!newType || loading} className="btn-primary flex-1">
                {loading ? 'Adicionando...' : 'Adicionar'}
              </button>
              <button onClick={() => { setShowAdd(false); setNewType(null); }} className="btn-secondary">
                Cancelar
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Integrations List */}
      {integrations.length === 0 ? (
        <div className="text-center py-16">
          <Plug className="w-16 h-16 mx-auto text-gray-600 mb-4" />
          <p className="text-gray-400 mb-4">Nenhuma integração configurada</p>
          <button onClick={() => setShowAdd(true)} className="btn-primary">
            Adicionar primeira integração
          </button>
        </div>
      ) : (
        <div className="grid gap-4">
          {integrations.map((integration) => {
            const config = INTEGRATION_CONFIG[integration.type as keyof typeof INTEGRATION_CONFIG];
            return (
              <div key={integration.id} className="card flex items-center justify-between">
                <div className="flex items-center gap-4">
                  <div
                    className="w-12 h-12 rounded-lg flex items-center justify-center text-2xl"
                    style={{ backgroundColor: `${config.color}20` }}
                  >
                    {config.emoji}
                  </div>
                  <div>
                    <div className="font-medium">{integration.name}</div>
                    <div className="text-sm text-gray-400 capitalize">{integration.type}</div>
                  </div>
                </div>

                <div className="flex items-center gap-3">
                  <span
                    className={`px-3 py-1 rounded-full text-xs flex items-center gap-1 ${
                      integration.status === 'connected'
                        ? 'bg-green-500/20 text-green-400'
                        : integration.status === 'error'
                        ? 'bg-red-500/20 text-red-400'
                        : 'bg-gray-500/20 text-gray-400'
                    }`}
                  >
                    {integration.status === 'connected' ? (
                      <Check className="w-3 h-3" />
                    ) : integration.status === 'error' ? (
                      <X className="w-3 h-3" />
                    ) : null}
                    {integration.status === 'connected'
                      ? 'Conectado'
                      : integration.status === 'error'
                      ? 'Erro'
                      : 'Desconectado'}
                  </span>

                  <button
                    onClick={() => handleTest(integration.id)}
                    className="p-2 rounded-lg hover:bg-dark-300 text-gray-400 hover:text-white transition-colors"
                    title="Testar conexão"
                  >
                    <RefreshCw className="w-5 h-5" />
                  </button>

                  <button
                    onClick={() => handleDelete(integration.id)}
                    className="p-2 rounded-lg hover:bg-red-500/20 text-red-400 transition-colors"
                    title="Remover"
                  >
                    <Trash2 className="w-5 h-5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Help Section */}
      <div className="mt-8 card">
        <h2 className="text-lg font-semibold mb-4">Configuração Manual</h2>
        <p className="text-gray-400 text-sm mb-4">
          Para configurar webhooks manualmente, use a URL base:
        </p>
        <code className="bg-dark-300 px-3 py-2 rounded text-sm text-primary-400">
          http://localhost:8000/api/webhooks/{{type}}
        </code>
        <p className="text-gray-500 text-xs mt-2">
          Substitua {{type}} por slack, whatsapp, discord ou telegram
        </p>
      </div>
    </div>
  );
}
