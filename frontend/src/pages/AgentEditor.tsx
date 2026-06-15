import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Save, Bot, Sparkles, Shield, MessageSquare, Database } from 'lucide-react';
import { useAgentStore } from '@/stores/agentStore';
import { agentsApi } from '@/services/api';

(window as any).agentsApi = agentsApi;

const DEFAULT_PROMPTS = {
  vendas: `Você é um especialista em vendas com 10 anos de experiência.
Seu objetivo é:
1. Qualificar leads fazendo perguntas estratégicas
2. Identificar dor e necessidade do cliente
3. Apresentar soluções que geram valor
4. Superar objeções de forma elegante
5. Fechar vendas de maneira consultiva

Mantenha um tom profissional, consultivo e focado em resultados.
Sempre tente entender o contexto antes de propor uma solução.`,

  suporte: `Você é um especialista em suporte ao cliente.
Seu objetivo é:
1. Resolver problemas de forma eficiente e amigável
2. Fornecer informações claras e precisas
3. Manter calma e profissionalismo em todas as situações
4. Escalar para atendentes humanos quando necessário

Para problemas técnicos, colete informações relevantes.
Seja empático e mostre que se importa com a experiência do cliente.`,

  atendimento: `Você é um assistente de atendimento prestativo e amigável.
Seu objetivo é:
1. Fornecer um atendimento excelente
2. Responder perguntas com precisão
3. Guiar clientes em seus processos
4. Manter um tom acolhedor e profissional

Seja paciente, ouvinte ativo e resolutivo.`,

  customizado: `Você é um assistente virtual inteligente e prestativo.
Forneça respostas úteis, precisas e relevantes.
Seja amigável mas profissional.`,
};

const TOOLS = [
  { id: 'websearch', name: 'Busca na Web', description: 'Pesquisar informações atualizadas' },
  { id: 'calculator', name: 'Calculadora', description: 'Cálculos matemáticos' },
  { id: 'current_time', name: 'Data/Hora', description: 'Obter data e hora atual' },
  { id: 'translate', name: 'Tradutor', description: 'Traduzir textos' },
  { id: 'summarize', name: 'Resumidor', description: 'Resumir textos longos' },
];

const INTEGRATIONS = [
  { id: 'slack', name: 'Slack', emoji: '💬' },
  { id: 'whatsapp', name: 'WhatsApp', emoji: '📱' },
  { id: 'discord', name: 'Discord', emoji: '🎮' },
  { id: 'telegram', name: 'Telegram', emoji: '✈️' },
];

export default function AgentEditor() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { selectedAgent, fetchAgent, createAgent, updateAgent, loading } = useAgentStore();

  const [formData, setFormData] = useState({
    name: '',
    description: '',
    niche: 'customizado' as 'vendas' | 'suporte' | 'atendimento' | 'customizado',
    system_prompt: DEFAULT_PROMPTS.customizado,
    tools: [] as string[],
    integrations: [] as string[],
    knowledge_base_id: '',
    settings: {
      max_iterations: 10,
      temperature: 0.7,
      memory_enabled: true,
    },
  });

  useEffect(() => {
    if (id) {
      fetchAgent(id);
    }
  }, [id]);

  useEffect(() => {
    if (selectedAgent && id) {
      setFormData({
        name: selectedAgent.name,
        description: selectedAgent.description || '',
        niche: selectedAgent.niche,
        system_prompt: selectedAgent.system_prompt,
        tools: selectedAgent.tools || [],
        integrations: selectedAgent.integrations || [],
        knowledge_base_id: selectedAgent.knowledge_base_id || '',
        settings: selectedAgent.settings || {},
      });
    }
  }, [selectedAgent]);

  const handleNicheChange = (niche: typeof formData.niche) => {
    setFormData({
      ...formData,
      niche,
      system_prompt: DEFAULT_PROMPTS[niche],
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (id) {
        await updateAgent(id, formData);
      } else {
        await createAgent(formData);
      }
      navigate('/agents');
    } catch (error) {
      console.error('Error saving agent:', error);
    }
  };

  const toggleTool = (toolId: string) => {
    setFormData(prev => ({
      ...prev,
      tools: prev.tools.includes(toolId)
        ? prev.tools.filter(t => t !== toolId)
        : [...prev.tools, toolId],
    }));
  };

  const toggleIntegration = (intId: string) => {
    setFormData(prev => ({
      ...prev,
      integrations: prev.integrations.includes(intId)
        ? prev.integrations.filter(i => i !== intId)
        : [...prev.integrations, intId],
    }));
  };

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <button
        onClick={() => navigate('/agents')}
        className="flex items-center gap-2 text-gray-400 hover:text-white mb-6"
      >
        <ArrowLeft className="w-5 h-5" />
        Voltar para Agentes
      </button>

      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">
          {id ? 'Editar Agente' : 'Novo Agente'}
        </h1>
        <p className="text-gray-400">
          {id ? 'Atualize as configurações do agente' : 'Crie um novo agente de IA'}
        </p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-8">
        {/* Basic Info */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Bot className="w-5 h-5 text-primary-500" />
            Informações Básicas
          </h2>

          <div className="space-y-4">
            <div>
              <label className="label">Nome do Agente</label>
              <input
                type="text"
                value={formData.name}
                onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                className="input"
                placeholder="Ex: Agente de Vendas"
                required
              />
            </div>

            <div>
              <label className="label">Descrição (opcional)</label>
              <input
                type="text"
                value={formData.description}
                onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                className="input"
                placeholder="Breve descrição do agente"
              />
            </div>

            <div>
              <label className="label">Nichos Pré-configurados</label>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {(['vendas', 'suporte', 'atendimento', 'customizado'] as const).map((niche) => (
                  <button
                    key={niche}
                    type="button"
                    onClick={() => handleNicheChange(niche)}
                    className={`p-3 rounded-lg border text-left transition-all ${
                      formData.niche === niche
                        ? 'border-primary-500 bg-primary-500/10'
                        : 'border-gray-700 hover:border-gray-600'
                    }`}
                  >
                    <div className="text-sm font-medium capitalize">{niche}</div>
                    <div className="text-xs text-gray-400 mt-1">
                      {niche === 'vendas' && 'Qualificação e fechamento'}
                      {niche === 'suporte' && 'Suporte técnico'}
                      {niche === 'atendimento' && 'Atendimento geral'}
                      {niche === 'customizado' && 'Prompt personalizado'}
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* System Prompt */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-yellow-500" />
            Prompt do Sistema
          </h2>
          <div className="mb-3">
            <label className="label">Templates Rápidos</label>
            <div className="flex gap-2 flex-wrap">
              <button
                type="button"
                onClick={async () => {
                  try {
                    const data = await (window as any).agentsApi?.getPresetPrompt('especialista_vendas');
                    if (data?.prompt) {
                      setFormData({ ...formData, system_prompt: data.prompt, niche: 'vendas' });
                    }
                  } catch (e) {
                    // Fallback to default
                    setFormData({ ...formData, system_prompt: DEFAULT_PROMPTS.vendas, niche: 'vendas' });
                  }
                }}
                className="px-3 py-1.5 text-sm bg-yellow-500/20 text-yellow-400 rounded hover:bg-yellow-500/30"
              >
                Especialista em Vendas (Solar/Piscina/Aquecimento)
              </button>
              <button
                type="button"
                onClick={() => handleNicheChange('suporte')}
                className="px-3 py-1.5 text-sm bg-green-500/20 text-green-400 rounded hover:bg-green-500/30"
              >
                Suporte Técnico
              </button>
              <button
                type="button"
                onClick={() => handleNicheChange('atendimento')}
                className="px-3 py-1.5 text-sm bg-blue-500/20 text-blue-400 rounded hover:bg-blue-500/30"
              >
                Atendimento Geral
              </button>
            </div>
          </div>
          <textarea
            value={formData.system_prompt}
            onChange={(e) => setFormData({ ...formData, system_prompt: e.target.value })}
            className="input min-h-[200px] font-mono text-sm"
            placeholder="Defina como o agente deve se comportar..."
          />
          <p className="text-sm text-gray-500 mt-2">
            Este prompt define a personalidade e comportamento do agente.
          </p>
        </div>

        {/* Tools */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Shield className="w-5 h-5 text-green-500" />
            Ferramentas
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {TOOLS.map((tool) => (
              <button
                key={tool.id}
                type="button"
                onClick={() => toggleTool(tool.id)}
                className={`p-3 rounded-lg border text-left transition-all ${
                  formData.tools.includes(tool.id)
                    ? 'border-green-500 bg-green-500/10'
                    : 'border-gray-700 hover:border-gray-600'
                }`}
              >
                <div className="font-medium">{tool.name}</div>
                <div className="text-xs text-gray-400">{tool.description}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Integrations */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-blue-500" />
            Integrações
          </h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {INTEGRATIONS.map((int) => (
              <button
                key={int.id}
                type="button"
                onClick={() => toggleIntegration(int.id)}
                className={`p-3 rounded-lg border text-center transition-all ${
                  formData.integrations.includes(int.id)
                    ? 'border-blue-500 bg-blue-500/10'
                    : 'border-gray-700 hover:border-gray-600'
                }`}
              >
                <div className="text-2xl mb-1">{int.emoji}</div>
                <div className="text-sm font-medium">{int.name}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Settings */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Database className="w-5 h-5 text-purple-500" />
            Configurações Avançadas
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="label">Max Iterações</label>
              <input
                type="number"
                value={formData.settings.max_iterations}
                onChange={(e) => setFormData({
                  ...formData,
                  settings: { ...formData.settings, max_iterations: parseInt(e.target.value) }
                })}
                className="input"
                min={1}
                max={50}
              />
            </div>
            <div>
              <label className="label">Temperatura (criatividade)</label>
              <input
                type="number"
                value={formData.settings.temperature}
                onChange={(e) => setFormData({
                  ...formData,
                  settings: { ...formData.settings, temperature: parseFloat(e.target.value) }
                })}
                className="input"
                min={0}
                max={1}
                step={0.1}
              />
            </div>
            <div>
              <label className="label">Memória Ativa</label>
              <label className="flex items-center gap-2 mt-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={formData.settings.memory_enabled}
                  onChange={(e) => setFormData({
                    ...formData,
                    settings: { ...formData.settings, memory_enabled: e.target.checked }
                  })}
                  className="w-5 h-5 rounded bg-dark-300 border-gray-600"
                />
                <span className="text-sm">Habilitar aprendizado</span>
              </label>
            </div>
          </div>
        </div>

        {/* Submit */}
        <div className="flex justify-end gap-4">
          <button
            type="button"
            onClick={() => navigate('/agents')}
            className="btn-secondary"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={loading}
            className="btn-primary flex items-center gap-2"
          >
            <Save className="w-5 h-5" />
            {loading ? 'Salvando...' : 'Salvar Agente'}
          </button>
        </div>
      </form>
    </div>
  );
}
